// 样例：按 spec/SPEC.md 与契约替换
import type { Greeter } from "./index.ts";

export class FakeGreeter implements Greeter {
  greet(name: string): string {
    return `hello, ${name}`;
  }
}
