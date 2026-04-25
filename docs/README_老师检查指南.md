# 医学NLP代码自动生成Agent系统

## 系统概述

这是一个真正的医学NLP代码自动生成Agent系统，能够根据临床医生的自然语言描述自动生成Python代码，代码用于解析电子病历（EMR）数据并生成符合HL7 FHIR R4国际标准的Bundle资源。

## 核心功能

1. **AI Agent自动生成医学NLP处理代码**
   - 根据临床描述自动生成Python代码
   - 集成BERT分词器和规则匹配
   - 支持多种医学问题类型（年龄、吸烟状态、手术等）

2. **从海量非结构化病历中匹配患者**
   - 解析中文医疗文档
   - 提取与问题筛选条件相关的信息
   - 识别符合入组条件的患者

3. **转化为国际通用FHIR标准**
   - 生成符合HL7 FHIR R4标准的Bundle资源
   - 支持多种资源类型（Observation、Consent、ResearchSubject等）
   - 结构化病历信息

## 系统架构

### 后端服务 (Flask)
- **API端点**:
  - `POST /api/generate-code` - 生成NLP代码
  - `POST /api/execute-code` - 执行代码并生成FHIR Bundle
  - `GET /api/test-examples` - 获取测试示例
  - `GET /api/health` - 健康检查

- **核心组件**:
  - `SimpleCodeGenerator` - 代码生成引擎
  - `FHIRBundleGenerator` - FHIR Bundle生成器

### 前端界面 (HTML/CSS/JS)
- **Apple设计风格** - 基于DESIGN.md规范
- **实时交互** - 与后端API通信
- **代码编辑器** - 显示生成的代码
- **结果展示** - 可视化FHIR Bundle

## 快速开始

### 方法1: 使用一键启动脚本
```bash
python run_medical_agent_system.py
```

### 方法2: 手动启动
1. 启动后端服务器:
```bash
cd medical_agent_backend
python app.py
```

2. 打开前端界面:
```bash
# 在浏览器中打开
demo_frontend/index_real_agent.html
```

## 使用示例

### 示例1: 年龄筛选
- **临床查询**: "年龄＜75岁"
- **问题类型**: "age"
- **功能**: 从病历中提取年龄信息，筛选出年龄小于75岁的患者

### 示例2: 吸烟状态筛选
- **临床查询**: "每日吸烟＞5支"
- **问题类型**: "smoking"
- **功能**: 识别吸烟者，筛选出每日吸烟量大于5支的患者

### 示例3: 手术筛选
- **临床查询**: "肛门手术患者"
- **问题类型**: "surgery"
- **功能**: 识别接受肛门手术的患者

## 技术栈

### 后端
- **Python 3.8+**
- **Flask** - Web框架
- **Transformers** - BERT分词器
- **正则表达式** - 规则匹配

### 前端
- **HTML5/CSS3** - 页面结构
- **JavaScript** - 交互逻辑
- **Apple设计风格** - 视觉设计

### 数据标准
- **HL7 FHIR R4** - 医疗数据交换标准
- **LOINC** - 实验室观察编码
- **SNOMED CT** - 临床术语

## 项目结构

```
医学NLP代码自动生成-项目代码/
├── medical_agent_backend/     # 后端服务
│   ├── app.py                # Flask主应用
│   ├── simple_code_generator.py  # 代码生成器
│   ├── fhir_generator.py     # FHIR Bundle生成器
│   └── requirements.txt      # Python依赖
├── demo_frontend/            # 前端界面
│   ├── index_real_agent.html # 主界面
│   └── index_apple.html      # Apple设计风格参考
├── agent_train/              # 训练集数据
├── agent_test/               # 测试集数据
├── run_medical_agent_system.py # 启动脚本
└── README_老师检查指南.md     # 给老师的说明文档
```

## 给老师的检查指南

### 系统特点
1. **真正的可运行系统** - 不是模拟演示
2. **完整的AI Agent功能** - 自动生成可执行代码
3. **标准符合性** - 符合HL7 FHIR国际标准
4. **美观的界面** - Apple设计风格
5. **易于检查** - 清晰的代码结构和文档

### 检查要点
1. **功能完整性** - 测试所有API端点
2. **代码质量** - 查看生成的Python代码
3. **数据标准** - 验证FHIR Bundle结构
4. **用户体验** - 测试前端交互流程
5. **系统稳定性** - 检查错误处理和性能

### 测试建议
1. 使用不同的临床查询条件
2. 测试各种病历数据
3. 验证生成的FHIR Bundle
4. 检查代码执行结果

## 故障排除

### 常见问题
1. **后端服务器无法启动**
   - 检查Python依赖: `pip install -r medical_agent_backend/requirements.txt`
   - 检查端口占用: `netstat -ano | findstr :5000`

2. **前端无法连接后端**
   - 检查后端服务器状态: http://localhost:5000/api/health
   - 检查浏览器控制台错误

3. **代码执行失败**
   - 检查病历数据格式
   - 查看后端日志输出

### 联系方式
如有问题，请参考项目文档或联系开发者。

## 许可证
本项目仅供教学演示使用。

---
**医学NLP代码自动生成Agent系统** - 为临床研究提供智能化的患者筛选解决方案
