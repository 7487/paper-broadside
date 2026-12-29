import { snapshots } from "../../snapshots.mjs";

export function getStaticPaths() {
  return Array.from(snapshots.values(), ({ key, text }) => ({
    params: { key },
    props: { text },
  }));
}

export const GET = ({ props }) => Response.json(props.text);
