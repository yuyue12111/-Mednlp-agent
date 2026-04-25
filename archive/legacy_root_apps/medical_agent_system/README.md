# 医学NLP代码自动生成自动化Agent系统

## 系统架构

这是一个真正的自动化Agent系统，能够：
1. 接收自然语言描述的临床筛选条件
2. 自动生成相应的Python NLP解析代码
3. 在VSCode中创建并运行生成的代码
4. 连接实际的FHIR服务器（localhost:3456）
5. 提供苹果风格的现代化UI

## 系统组件

### 1. 后端Agent服务 (Python)
- 自然语言处理引擎
- 代码生成模块
- VSCode集成接口
- FHIR服务器连接

### 2. 前端界面 (苹果风格)
- 现代化的苹果设计语言
- 实时交互界面
- 代码编辑和预览
- 执行结果展示

### 3. VSCode集成
- 自动创建Python文件
- 代码执行控制
- 结果捕获和显示

## 技术栈

### 后端
- **FastAPI**: 高性能Python Web框架
- **OpenAI API/本地LLM**: 自然语言理解
- **VSCode API**: 通过命令行和扩展集成
- **Requests**: FHIR服务器通信
- **WebSocket**: 实时通信

### 前端
- **React/Vue.js**: 现代化前端框架
- **Apple Design System**: 苹果风格UI组件
- **Monaco Editor**: 代码编辑器（VSCode核心）
- **WebSocket**: 实时更新

### 部署
- **Docker**: 容器化部署
- **VSCode Extension**: 可选扩展集成
- **独立Web应用**: 浏览器访问

## 工作流程

```
用户输入自然语言描述
    ↓
Agent解析并生成代码模板
    ↓
在VSCode中创建transformer_nlp.py
    ↓
用户确认/编辑代码
    ↓
Agent执行代码并连接FHIR服务器
    ↓
显示结果和FHIR Bundle
```

## 文件结构

```
medical_agent_system/
├── backend/
│   ├── main.py              # FastAPI主应用
│   ├── agent/
│   │   ├── nlp_processor.py # 自然语言处理
│   │   ├── code_generator.py # 代码生成
│   │   └── vscode_integration.py # VSCode集成
│   ├── api/
│   │   ├── endpoints.py     # API端点
│   │   └── websocket.py     # WebSocket通信
│   └── utils/
│       └── fhir_client.py   # FHIR服务器客户端
├── frontend/
│   ├── src/
│   │   ├── components/      # React组件
│   │   ├── styles/          # 苹果风格CSS
│   │   └── App.jsx          # 主应用
│   └── public/
│       └── index.html       # HTML入口
├── vscode-extension/
│   └── package.json         # VSCode扩展配置
└── docker-compose.yml       # Docker部署
```

## 苹果风格UI设计要点

### 颜色方案
- 主色调：深空灰、银色、白色
- 强调色：苹果蓝、绿色
- 背景：渐变和毛玻璃效果

### 设计元素
- 圆角设计：一致的圆角半径
- 阴影：微妙的多层阴影
- 动画：流畅的过渡动画
- 排版：San Francisco字体系统

### 组件设计
- 卡片式布局
- 分段控制
- 模态对话框
- 进度指示器

## API接口设计

### 1. 代码生成API
```http
POST /api/generate-code
Content-Type: application/json

{
  "clinical_query": "年龄＜75岁",
  "patient_id": "patient-123",
  "case_reports": [...]
}
```

### 2. 代码执行API
```http
POST /api/execute-code
Content-Type: application/json

{
  "code": "生成的Python代码",
  "working_dir": "项目路径",
  "fhir_server": "http://localhost:3456"
}
```

### 3. WebSocket实时通信
```javascript
// 连接状态
ws://localhost:8000/ws

// 消息类型
{
  "type": "code_generated",
  "data": { "file_path": "...", "code": "..." }
}

{
  "type": "execution_result",
  "data": { "output": "...", "bundle": {...} }
}
```

## 部署方式

### 方式1：独立Web应用
```bash
# 启动后端
cd backend
uvicorn main:app --reload --port 8000

# 启动前端
cd frontend
npm start
```

### 方式2：VSCode扩展
```bash
# 安装扩展
code --install-extension medical-agent.vsix

# 在VSCode中打开命令面板
# 输入: Medical Agent: Start
```

### 方式3：Docker部署
```bash
docker-compose up -d
```

## 开发计划

### 阶段1：核心Agent功能
- [ ] 自然语言解析基础
- [ ] 代码模板系统
- [ ] VSCode文件操作
- [ ] 基本UI框架

### 阶段2：完整集成
- [ ] FHIR服务器连接
- [ ] 实时WebSocket通信
- [ ] 苹果风格UI实现
- [ ] 错误处理和日志

### 阶段3：高级功能
- [ ] 代码智能建议
- [ ] 多条件组合
- [ ] 历史记录和版本控制
- [ ] 性能优化

## 预期效果

1. **临床医生**：输入自然语言描述，点击生成
2. **系统**：自动创建`transformer_nlp.py`文件
3. **VSCode**：打开并高亮显示生成的代码
4. **用户**：可编辑代码，点击运行
5. **系统**：执行代码，连接FHIR服务器，返回结果
6. **界面**：苹果风格展示结果和FHIR Bundle

## 技术挑战和解决方案

### 挑战1：自然语言到代码的准确转换
- **解决方案**：使用预定义模板+LLM微调
- **备选方案**：规则引擎+机器学习

### 挑战2：VSCode安全集成
- **解决方案**：使用VSCode命令行API
- **备选方案**：开发专用VSCode扩展

### 挑战3：实时通信和状态同步
- **解决方案**：WebSocket双向通信
- **备选方案**：Server-Sent Events

## 扩展性考虑

1. **支持更多筛选条件类型**
2. **集成更多LLM模型**
3. **多语言支持**
4. **团队协作功能**
5. **云部署和共享**

---

*这是一个真正的端到端自动化系统，将彻底改变临床研究筛选流程。*