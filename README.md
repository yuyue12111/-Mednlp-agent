# 医学 NLP 代码自动生成 Agent 毕业设计

这是整理并进入 Agent 化改造后的项目根目录。

当前主链路：

- 后端入口：`apps/backend/app.py`
- 前端入口：`apps/frontend/index.html`
- 训练与测试数据：`data/agent_train`、`data/agent_test`
- 任务资料与答辩材料：`docs/`
- 历史版本与实验实现：`archive/`

## 快速开始

首次运行，建议先在项目根目录创建独立环境并安装依赖：

```bash
.venv\Scripts\python -m pip install -r apps/backend/requirements.txt
```

如果还没有 `.venv`，先执行：

```bash
python -m venv .venv
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r apps/backend/requirements.txt
```

然后启动系统：

```bash
python run_medical_agent_system.py
```

或者双击：

```bat
启动系统.bat
```

说明：

- 根启动器会优先复用项目内 `.venv`
- 当前主链路后端依赖 Flask、Flask-CORS 和 OpenAI SDK，旧版实验依赖已不再作为默认运行环境要求
- 如果未配置 DeepSeek API Key，前端“自动模式”会回退到本地模板生成，保证演示可用

## Agent 生成配置

真实 Agent 生成通过 DeepSeek 的 OpenAI 兼容 API 调用。API Key 只从环境变量读取，不写入代码。

PowerShell 示例：

```powershell
$env:DEEPSEEK_API_KEY="你的 API Key"
$env:DEEPSEEK_BASE_URL="https://api.deepseek.com"
$env:DEEPSEEK_MODEL="deepseek-v4-flash"
$env:AGENT_MAX_REPAIR_ROUNDS="2"
python run_medical_agent_system.py
```

生成模式：

- `agent`：强制走 DeepSeek Agent 生成、知识检索、静态校验和沙盒验证。
- `template`：只走本地模板生成，用于稳定兜底。
- `auto`：有 `DEEPSEEK_API_KEY` 时走 Agent；没有 Key 或 Agent 失败时回退模板。

新增接口：

- `POST /api/generate-code`：新增 `mode` 参数，返回 `generation_mode`、`generation_trace`、`retrieved_examples`、`repair_rounds`。
- `POST /api/agent-generate-and-run`：一次性完成 Agent 生成、沙盒执行、失败修复和 FHIR Bundle 返回。
- `POST /api/batch-preprocess`：将多患者非结构化病历文本切分为候选患者列表和 `case_reports`。
- `POST /api/batch-screen-candidates`：生成一次筛选代码，并对多名候选患者逐个执行，返回符合条件的候选人列表。

## 批量候选人筛选模式

前端新增“批量筛选”工作区，适合演示真实任务流程：

1. 输入筛选条件，例如 `肛门手术患者`、`不吸烟`、`接受放疗的患者`。
2. 在多患者文本框中按患者分段粘贴非结构化病历，例如：

```text
P001 患者A
主诉：……
既往史：……
手术史：……

P002 患者B
主诉：……
个人史：……
诊断：……
```

3. 点击“一键筛选候选人”，系统会执行：

```text
批量预处理 -> 生成筛选代码 -> 对每个候选患者执行代码 -> 汇总候选人列表和FHIR Bundle
```

批量模式默认使用 `auto`：配置了 `DEEPSEEK_API_KEY` 时走 Agent 生成，没有 Key 时使用本地模板兜底。

## 目录结构

```text
apps/
  backend/
    app.py              Flask 入口与路由
    agent_*.py          Agent 配置、知识检索、校验与生成链路
    deepseek_client.py  DeepSeek API 兼容客户端
    query_parser.py     查询解析
    code_generator.py   代码生成
    code_executor.py    生成代码执行器
    text_preprocessor.py
    sample_queries.py
    test_data.py
  frontend/
    index.html          主前端页面

archive/
  legacy_*              旧版本页面、旧后端、旧 demo

data/
  agent_train/          训练集
  agent_test/           测试集
  origin_data/          原始数据

docs/
  README_原题.md
  教学文档.pdf
  README_老师检查指南.md
  DESIGN.md
  启动指南.md
  materials/            PPT、检查报告等材料

scripts/
  run_medical_agent_system.py
  run_system.py
  start_backend.bat
  check_*.py
  test_*.py
```

## 已完成的重构

第一阶段：

- 清理根目录，把代码、数据、文档、脚本分层
- 归档旧版本，保留一条清晰运行主线
- 统一启动脚本和根目录入口

第二阶段：

- 把原本 1500+ 行的后端巨型文件拆成模块
- 将查询解析、代码生成、代码执行从 Flask 入口中分离
- 保留现有前端 API 兼容性
- 完成基础链路验证：
  - `smoking` 生成与执行通过
  - `age` 生成与执行通过

第三阶段：

- 新增系统内部 Agent 代码生成链路，不再只把 Cline + DeepSeek 作为外部开发工具
- 从 `data/agent_train` 与 `data/agent_test` 检索历史任务、FHIR FSH 和参考代码
- 支持 DeepSeek 生成、静态校验、沙盒执行和最多 2 轮错误反馈修复
- 保留模板生成作为兜底，提升答辩演示稳定性
- 前端新增生成模式选择、Agent 工作流日志和检索依据展示

第四阶段：

- 新增任务数据模式：多患者非结构化病历批量输入与候选人筛选
- 后端支持批量预处理、一次生成代码、多患者逐个沙盒执行
- 前端新增候选人列表与选中患者 FHIR Bundle 两栏展示

## 当前重构原则

- 保留能演示、能继续开发的主版本
- 不直接删除旧实现，统一放入 `archive/`
- 优先把结构理顺，再逐步优化算法细节

## 下一步建议

下一轮可以继续做第五阶段增强：

1. 扩展更多类别的本地规则与 FHIR 资源映射。
2. 增加真实 DeepSeek 调用的离线记录与案例报告导出。
3. 为 `agent_generator.py`、`agent_knowledge.py` 增加更系统的单元测试。
4. 逐步增强每一类医学问题的匹配规则和 FHIR 表达精度。
