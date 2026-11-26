# 0020. 选型：Node 语言模板

- 状态：已采纳
- 日期：2026-11-25
- 调研日期：2026-11-25（检索与实测由 `researcher` 完成，嵌套 workspace 与离线更新锁文件由总包补测）
- 决策者：Claude（Opus 5.5）提议，用户 2026-11-25 确认
- 影响节点：Node 模板生成的目标项目

## 结论

| 能力 | 选择 | 类型 |
|---|---|---|
| 包管理与节点间导入 | `npm` workspaces，每个节点一个包 `@<项目标识>/<节点路径，斜杠改为短横线>` | 成品（随 Node 自带） |
| 测试 | 内置 `node:test`，内置 JUnit 报告器 | 成品（随 Node 自带） |
| 语言 | TypeScript：Node 直接运行 `.ts`（类型剥离），类型检查用 `typescript` 包的 `tsc --noEmit`，Node 内置模块的类型用 `@types/node` `^24` | 库（开发依赖） |
| 格式化与静态检查 | Biome（一个工具） | 库（开发依赖） |
| 锁文件漂移检查 | `npm ci --dry-run --offline` | 成品 |
| CI | `actions/setup-node`，按 SHA 固定，`cache: npm` | 成品 |
| 运行环境 | Node 24 LTS 及以上 | 成品 |

## 候选对比

| 能力 | 选择 | 备选与否决理由 | 依据 |
|---|---|---|---|
| 包管理 | npm | pnpm、yarn：Node 25 起官方不再随发行版提供 corepack，需要另外安装 | https://nodejs.org/docs/latest-v25.x/api/corepack.html |
| 测试 | `node:test` | vitest、jest：多一个依赖；`node:test` 已稳定（Stability 2），且内置 JUnit 报告器。两者没做功能对比 | https://nodejs.org/docs/latest-v24.x/api/test.html，实测 |
| 语言 | TypeScript | JavaScript 加 JSDoc：零依赖，但契约接口没有类型检查。类型剥离自 v24.12.0 起稳定；不支持 `enum`、带运行时代码的 namespace、参数属性（实测 `enum` 报 `ERR_UNSUPPORTED_TYPESCRIPT_SYNTAX`） | https://nodejs.org/docs/latest-v24.x/api/typescript.html，实测 |
| 格式化与静态检查 | Biome 2.6.9（实测） | Prettier 加 ESLint：两个工具两套配置（未取证配置量）；oxlint 加 oxfmt：oxfmt 2026-02 才进入 beta，现在是否到 1.0 未验证 | https://biomejs.dev/blog/、https://oxc.rs/blog/2026-02-24-oxfmt-beta |
| 漂移检查 | `npm ci --dry-run --offline` | `npm install --package-lock-only --dry-run`：漂移时仍返回 0，不能用作检查（实测） | 实测 npm 11.16.0 |

## 实测要点

- 嵌套节点：`modules/domains/todo` 与其子节点 `modules/domains/todo/sub` 都可以是 workspace 包，安装与导入正常
- 新增节点：把路径加进根 `package.json` 的 `workspaces` 后，漂移检查返回 1；`npm install --package-lock-only --offline` 离线更新锁文件后返回 0
- 单节点测试：`node --test <目录>` 会把目录当作模块报错，要写成 `node --test "modules/<节点>/**/*.test.ts"`
- JUnit 输出：`<testsuites>` 下直接是 `<testcase>`，失败信息既有属性又有子元素，`run_tests.py` 要兼容这两种写法
- TypeScript：用 `verbatimModuleSyntax` 时包要声明 `"type": "module"`；导入要写 `.ts` 扩展名；Node 会忽略 `tsconfig.json` 的 `paths`
- Biome：`biome init` 默认读取 `.gitignore`，没有这个文件就报错（实测）
- `@types/node`：不装时 `tsc` 对 `node:test`、`node:assert` 报 TS2591（总包实测）；Node 自身不带类型声明，没有替代，用户 2026-11-25 确认采用

## 隔离与替换

工具只出现在根 `package.json` 的脚本、`biome.json`、`tsconfig.json`、CI 和 `run_tests.py` 的 Node 分支里。以后换测试框架或格式化工具，只需改这几处。

## 风险

- `typescript` 7（Go 实现）2026-07 才正式发布，完整编程 API 要到 7.1；版本约束写 `^7`
- 目标项目同时需要 Node 与 python3（工具链脚本是 Python 标准库脚本，ADR 0005），`doctor` 要检查两者
- 安装 `typescript` 与 Biome 需要联网，离线环境下只能用已安装的缓存
