# 样例：按 spec/SPEC.md 与契约替换
class FakeGreeter:
    """Greeter 的 fake：行为固定，供使用方测试。"""

    def greet(self, name: str) -> str:
        return f"hello, {name}"
