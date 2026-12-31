import { test } from "node:test";
import assert from "node:assert/strict";
import { inspectControls, unnamedControls } from "./control-labels.mjs";

test("一个输入框的标签不能替同页其他输入框通过检查", () => {
  assert.deepEqual(
    unnamedControls(`
    <label>稿件 <span><input></span></label><input type=file id=photo>
    <label for="a">姓名</label><input id=a><input name=b>
    <label>类别<select></select><select id=second></select></label>
  `),
    ["input#photo", "input[name=b]", "select#second"],
  );
});
test("显式关联优先，隐式标签跳过隐藏项，只关联首个可标注元素", () => {
  assert.deepEqual(
    unnamedControls(`
    <label for=x>文字<input id=y></label><input id=x>
    <label>提示<input type=hidden><textarea></textarea></label>
    <label>动作<button>选取</button><input id=extra></label>
    <input type=submit><input type=reset>
  `),
    ["input#y", "input#extra"],
  );
});
test("空白、无效引用、注释和示例代码不构成标签", () => {
  assert.deepEqual(
    unnamedControls(`
    <input aria-labelledby="missing title"><b id=title>选择</b>
    <select aria-label="  " title="" aria-labelledby="missing"></select>
    <label><textarea>预填值</textarea></label>
    <label><select><option>选项</option></select></label>
    <input aria-label="关键词"><textarea title="说明"></textarea>
    <!-- <input> --><script>const s = "<input>"</script>
  `),
    ["select", "textarea", "select"],
  );
});
test("直接引用按钮可用其文字或图标说明，不借用嵌套控件及表单值", () => {
  assert.deepEqual(
    unnamedControls(`
    <button type="button" id="x">姓名</button><input aria-labelledby="x">
    <button id=icon><img alt="搜索"></button><input aria-labelledby="icon">
    <label for=y><button>嵌套按钮</button></label><input id=y>
    <textarea id=t>预填值</textarea><input id=a aria-labelledby=t>
    <select id=s><option>选项</option></select><input id=b aria-labelledby=s>
    <button id=empty> </button><input id=c aria-labelledby=empty>
  `),
    ["input#y", "textarea#t", "input#a", "select#s", "input#b", "input#c"],
  );
});
test("仅图片提交按钮接受非空 alt，缺失时仍检查其他名称", () => {
  assert.deepEqual(
    unnamedControls(`
    <input type="image" src="a.png" alt="搜索">
    <input type=IMAGE alt=" " id=blank><input type=image id=missing>
    <input type=image aria-label="查找"><label>查找<input type=image></label>
    <input type=text alt="无效" id=text>
  `),
    ["input#blank", "input#missing", "input#text"],
  );
});
test("显式标签与 ARIA 引用均绑定树中首个同名 ID", () => {
  assert.deepEqual(
    unnamedControls(`
    <div id=x></div><label for=x>姓名</label><input id=x>
    <label for=y>保留</label><input id=y><span id=y></span>
    <span id=z></span><b id=z>后出现</b><input id=ref aria-labelledby=z>
  `),
    ["input#x", "input#ref"],
  );
});
test("标签内隐藏的装饰不算名称，直接引用的隐藏说明可以命名", () => {
  assert.deepEqual(
    unnamedControls(`
    <label><span aria-hidden=true>★</span><input id=a></label>
    <label><span hidden>隐藏</span><input id=b></label>
    <span hidden id=c>说明</span><input aria-labelledby=c>
    <button id=d><img aria-hidden=true alt="装饰"></button><input id=e aria-labelledby=d>
  `),
    ["input#a", "input#b", "input#e"],
  );
});
test("从同一解析树报告重复 ID，覆盖单引号、无引号与实体编码", () => {
  assert.deepEqual(
    inspectControls(`
    <i id=x></i><i id='x'></i><i id="&#120;"></i>
    <div ID=y></div><div id=y></div><div id=Y></div>
    <!-- <i id=y></i> --><script>const text = '<div id=Y>'</script>
  `),
    { unnamed: [], duplicateIds: ["x", "y"] },
  );
});
test("整组暂时隐藏的确认框仍检查内部标签文字，不给外部控件命名", () => {
  assert.deepEqual(
    unnamedControls(`
    <label hidden><input type=checkbox id=privacyOk>已检查</label>
    <label hidden><input type=checkbox id=empty></label>
    <label hidden for=outer>隐藏</label><input id=outer>
  `),
    ["input#empty", "input#outer"],
  );
});
test("候选项和脚本开启时不显示的后备文本不能充当标签", () => {
  assert.deepEqual(
    unnamedControls(`
    <label><input list=cities><datalist id=cities><option>巴黎</option></datalist></label>
    <label for=name><noscript>姓名</noscript></label><input id=name>
    <label>地点<input list=cities></label>
    <span id=hint><noscript>备注</noscript></span><textarea aria-labelledby=hint></textarea>
  `),
    ["input", "input#name", "textarea"],
  );
});
test("显式和隐式标签可使用可见图标的名称，排除装饰和嵌套控件", () => {
  assert.deepEqual(
    unnamedControls(`
    <label><span role=img aria-label="搜索"></span><input></label>
    <label for=q><span><span role=img aria-label="查询"></span></span></label><input id=q>
    <label><span role=img aria-label=" "></span><input id=blank></label>
    <label><span role=img aria-label="装饰" aria-hidden=true></span><input id=hidden></label>
    <label for=x><button role=img aria-label="按钮"></button></label><input id=x>
    <span hidden id=h><span hidden>说明</span></span><input aria-labelledby=h>
  `),
    ["input#blank", "input#hidden", "input#x"],
  );
});
