# 样例：按 spec/SPEC.md 与契约替换
from {{节点模块名}} import Greeter
from {{节点模块名}}.fake import FakeGreeter


def test_fake_greets_by_name():
    greeter: Greeter = FakeGreeter()
    assert greeter.greet("devkit") == "hello, devkit"
