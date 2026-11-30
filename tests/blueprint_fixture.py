"""Shared design records and the normal blueprint CLI entry for integration tests."""

import json

from test_design_readiness import run

CAP = """
[[capabilities]]
id="service"
title="处理申请"
requirements=[]
[[capabilities]]
id="refund"
parent="service"
title="原路退款"
requirements=["R1","R2"]
"""
S2 = """goal="Refund"
boundaries="Payments and alerts"
journey="Submit a refund"
failure="Reject duplicate"
components=["账务","通知"]
[[relationships]]
source="账务"
target="通知"
contract="通知已退款"
"""
AREAS = """[[areas]]
id="funds"
ownership="账务"
requirements=["R1"]
contract="退还款项"
maturity="detailed"
reason="账务拥有退款状态"
alternative="并入通知"
reconsider_if="统一责任人可调整"
decision_ref="docs/decisions/refund.md"
depends_on=[]
[[areas]]
id="notify"
ownership="通知"
requirements=["R2"]
contract="收取退款事件"
maturity="outline"
depends_on=["funds"]
[[domains]]
id="settlement"
title="结算"
areas=["funds","notify"]
[[domains]]
id="refund_policy"
title="退款规则"
parent="settlement"
areas=["funds"]
"""


def view(root, *args):
    result = run(root, "design", "blueprint", *args)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)
