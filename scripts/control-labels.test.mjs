import { test } from "node:test";
import assert from "node:assert/strict";
import { unnamedControls } from "./control-labels.mjs";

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
