// 样例：按 spec/SPEC.md 与契约替换
import assert from "node:assert/strict";
import { test } from "node:test";
import { FakeGreeter } from "../src/fake.ts";
import type { Greeter } from "../src/index.ts";

test("fake greets by name", () => {
  const greeter: Greeter = new FakeGreeter();
  assert.equal(greeter.greet("devkit"), "hello, devkit");
});
