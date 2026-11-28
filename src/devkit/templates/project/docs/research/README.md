# 项目资料目录

从项目根运行 `devkit intake scan`，把 ZIP、单个源文件或整个资料目录复制到返回的 `inbox`。默认使用 `docs/research/raw/`。固定布局中的 `[intake_inboxes].root` 优先。如果扫描报告 `gap`，先按报告处理，或使用实际显示的仓外目录。升级前留在仓外的待收件仍在原处。若 scan 显示 `previous_inbox`，用 `devkit intake scan <原投递件路径>` 和 `devkit intake receive <原投递件路径>` 逐件处理。

有写权的会话运行 `devkit intake receive <投递路径>`，保存返回的来源号。运行 `devkit intake verify <来源号>` 核对原件。要整理展开件，运行 `devkit intake verify <来源号> --output docs/research/extracted/<来源号>`。此目录须为新位置，不同来源中的同名文件各自保留。原件及展开件均由 Git 忽略。

助手按收件规程分类。只在允许共享后通过 `devkit intake publish` 发布摘要；程序维护 `docs/research/notes/<专题>/INDEX.md`、摘要和 `SOURCE.md`，并从 `docs/INDEX.md` 登记专题。私有资料的回执保存在仓外。完整操作见[收件助手指引](../../toolkit/skills/research-digest/curation.md)。
