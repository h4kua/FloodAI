import { test } from "node:test";
import assert from "node:assert/strict";
import { toBilingual } from "./zhOverlay.js";

test("known text gets Chinese in front", () => {
  assert.equal(toBilingual("Home"), "首页 Home");
  assert.equal(toBilingual("  Refresh "), "  刷新 Refresh ");
});

test("pattern fills the changing part, translating known parts", () => {
  assert.equal(toBilingual("5 min ago"), "5分钟前 5 min ago");
  assert.equal(toBilingual("Weather for the next 3 days"), "未来3天的天气 Weather for the next 3 days");
});

test("unknown, empty, number-only and already Chinese texts are left alone", () => {
  assert.equal(toBilingual("Kampung Melayu"), null);
  assert.equal(toBilingual("42 %"), null);
  assert.equal(toBilingual(""), null);
  assert.equal(toBilingual("首页 Home"), null);
});

test("a text made of known sentences is translated sentence by sentence", () => {
  assert.equal(toBilingual("Water tends to rise. Things are improving."),
    "水位有上涨趋势。情况正在好转。 Water tends to rise. Things are improving.");
});

test("number-only slots and comma lists", () => {
  assert.equal(toBilingual("17 Dec"), "12月17日 17 Dec");
  assert.equal(toBilingual("Thursday 17 December"), "12月17日 星期四 Thursday 17 December");
  assert.equal(toBilingual("checked through 17 Dec"), null);
  assert.equal(toBilingual("In the last 14 days: 13 reached High or Very high, 1 went no higher than Medium."),
    "最近14天：13天达到高或很高，1天最高为中。 In the last 14 days: 13 reached High or Very high, 1 went no higher than Medium.");
});

test("a pattern never spans sentences and never leaves plain English words inside Chinese", () => {
  const text = "Flood risk is high today. 2 posts are at the highest level (Siaga 1), worst at Rumah Pompa Atma Jaya. Need help: BPBD 117.";
  const out = toBilingual(text);
  assert.equal(out, `今天洪水风险很高。2个水位站处于最高级别（Siaga 1），最严重的在Rumah Pompa Atma Jaya。需要帮助：BPBD 117。 ${text}`);
  assert.equal(out.split("Flood risk is high today.").length, 2); // the English appears once, not twice
  assert.equal(toBilingual("worst at some plain words here. Another plain sentence."), null);
});
