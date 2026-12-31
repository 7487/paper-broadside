"""Offline, deterministic TD3+BC update probe. Does not train on benchmark data.

Usage: python audit.py [--source DIR] [--out FILE]
DIR must contain the two verified MIT-licensed upstream files, see README.
Only the two checked modules are loaded. All edits are in memory, never in place.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import sys
import types

os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
import numpy as np
import torch

ROOT = Path(__file__).resolve().parent
REV = "8791ad7d7656cb8396f1b3ac8c37f170b2a2dd5f"
SHA = {
    "TD3_BC.py": "2d4d5c20f21cd90ca27982864ad589f6960b1d84f0f14bed80ca1db6f2beab45",
    "utils.py": "21a2a52fba02714569d8f0ab0795429a9c637571c59dee0ca02bbdeb54d007a4",
}
ALPHA = 2.5
ATOL = 2e-6
BATCH = 256
OLD = "lmbda = self.alpha/Q.abs().mean().detach()"
NEW = "lmbda = self.alpha/self.critic.Q1(state, action).abs().mean().detach()"


def verified(src, name):
    raw = (src / name).read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != SHA[name]:
        raise ValueError("Source checksum mismatch: " + name)
    return raw.decode("utf-8")


def module_from(text, name):
    obj = types.ModuleType(name)
    exec(compile(text, name + ".py", "exec"), obj.__dict__)
    return obj


def close(got, want, name, tol=ATOL):
    if not math.isclose(got, want, rel_tol=0, abs_tol=tol):
        raise AssertionError(f"{name}: {got} vs {want}")


def require(cond, name):
    if not cond:
        raise AssertionError(name)


def theory(x, a, slope, dim, policy):
    """Analytic check. The actor parameter tested is the FIRST output bias."""
    lam = ALPHA / abs(1 + slope * (x if policy else a))
    loss = lambda b: -lam * (1 + slope * math.tanh(b)) + (math.tanh(b) - a)**2 / dim
    b = math.atanh(x)
    grad = (2 * (x-a) / dim - lam * slope) * (1-x*x)
    # Hold lambda fixed in each stencil, as required by Eq. (5) and detach().
    fd = {}
    for h in (1e-3, 1e-4, 1e-5):
        val = (loss(b+h)-loss(b-h))/(2*h)
        close(val, grad, "central difference", 4e-6)
        fd[str(h)] = val
    return dict(weight=lam, loss=loss(b), grad_b=grad, finite_diff=fd)


def run_case(impl, replay, tag, a, x, slope, dim, policy, seed=7):
    torch.manual_seed(seed)
    np.random.seed(seed)
    net = impl.TD3_BC(1, dim, 1.0)
    require(net.policy_freq == 2 and net.alpha == ALPHA, "default configuration")
    require(net.actor.l3.bias.device.type == "cpu", "cpu required")
    with torch.no_grad():
        for model in (net.actor, net.critic):
            for p in model.parameters():
                p.zero_()
        net.actor.l3.bias[0] = math.atanh(x)
        # Both heads implement Q(s,u) = 1 + slope*u[0] on [-1,1].
        for first, second, last in ((net.critic.l1, net.critic.l2, net.critic.l3),
                                    (net.critic.l4, net.critic.l5, net.critic.l6)):
            first.weight[0, 1] = slope
            first.bias[0] = 2
            second.weight[0, 0] = last.weight[0, 0] = 1
            last.bias[0] = -1
        net.actor_target.load_state_dict(net.actor.state_dict())
        net.critic_target.load_state_dict(net.critic.state_dict())
    # One terminal record. Upstream sample() returns BATCH copies, with replacement.
    buf = replay.ReplayBuffer(1, dim, max_size=1)
    buf.device = torch.device("cpu")
    buf.convert_D4RL(dict(observations=np.zeros((1,1)), next_observations=np.zeros((1,1)),
                          actions=np.array([[a]+[0.]*(dim-1)]),
                          rewards=np.array([1+slope*a]), terminals=np.ones(1)))
    buf.normalize_states()
    b = net.actor.l3.bias
    start = b.detach()[0].item()
    before = [p.detach().clone() for p in net.critic.parameters()]
    net.train(buf, BATCH)
    require(not net.actor_optimizer.state and b.grad is None, "actor stepped too early")
    close(b.detach()[0].item(), start, "initial bias", 0)
    # Read local tensors on return from the untouched Python train() body.
    probe = {}
    target = net.train.__func__.__code__

    def profile(frame, event, result):
        if frame.f_code is target and event == "return" and "lmbda" in frame.f_locals:
            loc = frame.f_locals
            probe.update(weight=loc["lmbda"].item(), loss=loc["actor_loss"].item(),
                         detached=not loc["lmbda"].requires_grad,
                         critic_loss=loc["critic_loss"].item(), q_mean=loc["Q"].mean().item(),
                         first_action=loc["action"][0,0].item(), first_pi=loc["pi"][0,0].item())
    prior = sys.getprofile()
    try:
        sys.setprofile(profile)
        net.train(buf, BATCH)
    finally:
        sys.setprofile(prior)
    require(net.total_it == 2 and probe["detached"], "actor update and detached weight")
    require(all(torch.equal(old,new) for old,new in zip(before,net.critic.parameters())),
            "critic weights must not move")
    close(probe["first_action"], a, "data action")
    close(probe["first_pi"], x, "policy action")
    close(probe["critic_loss"], 0, "critic loss", 0)
    close(probe["q_mean"], 1+slope*x, "actor objective Q")
    after = b.detach()[0].item()
    probe.update(grad_b=b.grad[0].item(), delta_b=after-start, bias_before=start,
                 bias_after=after, pi_after=net.actor(torch.zeros(1,1))[0,0].item())
    expected = theory(x, a, slope, dim, policy)
    for k in ("weight","loss","grad_b"):
        close(probe[k], expected[k], k)
    require((after-start)*expected["grad_b"] < 0, "Adam direction")
    require((probe["pi_after"]-x)*expected["grad_b"] < 0, "policy direction")
    return {"id": tag, "path": "upstream" if policy else "eq5_variant",
            "a": a, "x": x, "slope": slope, "dim": dim, "seed": seed,
            "analytic": expected, "observed": probe}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source", type=Path, default=ROOT.parents[2]/"upstream")
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    source = verified(args.source, "TD3_BC.py")
    require(source.count(OLD) == 1, "single change")
    replay = module_from(verified(args.source,"utils.py"), "upstream_buffer")
    code = module_from(source, "upstream_td3")
    paper = module_from(source.replace(OLD, NEW), "eq5_variant")
    code.device = paper.device = torch.device("cpu")
    cases = [
        ("same", .5, .5, 1, 1),
        ("flip", -.5, .5, 1, 1),
        ("mirror", .5, -.5, -1, 1),
        ("same_direction", 0., .5, 1, 1),
        ("three_dimensions", -.5, .5, 1, 3),
    ]
    rows = []
    for case in cases:
        left = run_case(paper, replay, *case, False)
        right = run_case(code, replay, *case, True)
        flip = left["observed"]["delta_b"]*right["observed"]["delta_b"] < 0
        require(flip == (case[0] in ("flip","mirror")), "direction classification")
        rows.extend([left, right])
        for row in (left, right):
            o = row["observed"]
            print(f'{case[0]:17} {row["path"]:12} lambda={o["weight"]:8.5f} '
                  f'L={o["loss"]:9.5f} grad_b={o["grad_b"]:+9.5f} '
                  f'delta_b={o["delta_b"]:+.7f} pi_after={o["pi_after"]:+.7f}')
    # Heterogeneity check with random initialization and nonzero critic updates.
    extra = random_check(code, paper, replay)
    output = dict(commit=REV, sha256=SHA, python=platform.python_version(), torch=torch.__version__,
                  numpy=np.__version__, device="cpu", batch=BATCH, alpha=ALPHA, atol=ATOL,
                  changed_line=[OLD,NEW], cases=rows, random_check=extra)
    if args.out:
        args.out.write_text(json.dumps(output, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    print("PASS: 5 paired controls; 3 paired synthetic batches. No benchmark returns measured.")

def random_check(code, paper, replay):
    """Not D4RL. No engineered parameters; compare both routes on matched inputs."""
    checks = []
    for seed in range(3):
        rng = np.random.default_rng(seed)
        data = dict(observations=rng.normal(size=(512,11)), actions=rng.uniform(-1,1,(512,3)),
                    next_observations=rng.normal(size=(512,11)), rewards=rng.normal(size=512),
                    terminals=(rng.random(512)<0.1).astype(float))
        pair = []
        for variant in (paper,code):
            torch.manual_seed(seed)
            np.random.seed(seed)
            net = variant.TD3_BC(11,3,1.0)
            buf = replay.ReplayBuffer(11,3,max_size=512)
            buf.device = torch.device("cpu")
            buf.convert_D4RL(data)
            buf.normalize_states()
            # Inspect the actor batch after training by restoring its sampling state.
            net.train(buf,BATCH)
            np_state = np.random.get_state()
            prior = [p.detach().clone() for p in net.critic.parameters()]
            observations = {}
            target = net.train.__func__.__code__
            def profile(frame, event, result):
                if frame.f_code is target and event == "return" and "lmbda" in frame.f_locals:
                    loc = frame.f_locals
                    observations.update(weight=loc["lmbda"].item(), pi=loc["pi"].detach(),
                                        state=loc["state"], action=loc["action"])
            prev = sys.getprofile()
            try:
                sys.setprofile(profile)
                net.train(buf,BATCH)
            finally:
                sys.setprofile(prev)
            np.random.set_state(np_state)
            state, action = buf.sample(BATCH)[:2]
            require(torch.equal(state, observations["state"]) and torch.equal(action, observations["action"]),
                    "sampling replay")
            post = [p.detach().clone() for p in net.critic.parameters()]
            require(any(not torch.equal(x,y) for x,y in zip(prior,post)), "nonzero critic update")
            with torch.no_grad():
                arg = action if variant is paper else observations["pi"]
                den = net.critic.Q1(state,arg).abs().mean().item()
                close(den*observations["weight"], ALPHA, "measured denominator")
            g = torch.cat([p.grad.flatten() for p in net.actor.parameters()]).double()
            pair.append((post, observations, g))
        l,r = pair
        require(all(torch.equal(u,v) for u,v in zip(l[0],r[0])), "paired critic mismatch")
        require(all(torch.equal(l[1][k],r[1][k]) for k in ("pi","action","state")), "paired data mismatch")
        cosine = torch.dot(l[2],r[2])/(l[2].norm()*r[2].norm())
        checks.append(dict(seed=seed, eq5_weight=l[1]["weight"], code_weight=r[1]["weight"],
                           grad_cosine=cosine.item(), paired_critic_exact=True))
        print("synthetic",checks[-1])
    return checks


if __name__ == "__main__":
    main()
