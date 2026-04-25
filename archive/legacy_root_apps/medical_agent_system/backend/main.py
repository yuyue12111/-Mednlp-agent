"""
医学NLP代码自动生成Agent系统 - 后端主服务
基于FastAPI的自动化Agent，集成VSCode和FHIR服务器
"""

import os
import sys
import json
import uuid
import asyncio
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import uvicorn

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

from backend.agent.nlp_processor import NLPProcessor
from backend.agent.code_generator import CodeGenerator
from backend.agent.vscode_integration import VSCodeIntegration
from backend.utils.fhir_client import FHIRClient

# 初始化FastAPI应用
app = FastAPI(
    title="医学NLP代码自动生成Agent系统",
    description="基于大语言模型的医学病历结构化提取逻辑自动生成系统",
    version="1.0.0"
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制来源
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局组件实例
nlp_processor = None
code_generator = None
vscode_integration = None
fhir_client = None

# WebSocket连接管理器
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            await connection.send_text(message)

manager = ConnectionManager()

# 数据模型
class ClinicalQuery(BaseModel):
    """临床筛选条件查询"""
    query: str = Field(..., description="自然语言描述的临床筛选条件，如'年龄＜75岁'")
    patient_id: Optional[str] = Field("test-patient-123", description="患者ID")
    case_reports: Optional[List[Dict[str, Any]]] = Field(None, description="临床报告数据")
    fhir_server: Optional[str] = Field("http://localhost:3456/api/fhir/baseDstu3", description="FHIR服务器地址")

class CodeExecutionRequest(BaseModel):
    """代码执行请求"""
    code: str = Field(..., description="要执行的Python代码")
    working_dir: str = Field(..., description="工作目录路径")
    patient_id: str = Field(..., description="患者ID")
    fhir_server: str = Field("http://localhost:3456/api/fhir/baseDstu3", description="FHIR服务器地址")

class VSCodeFileRequest(BaseModel):
    """VSCode文件操作请求"""
    file_path: str = Field(..., description="文件路径")
    content: Optional[str] = Field(None, description="文件内容（如为创建/更新）")
    action: str = Field(..., description="操作类型：create, read, update, delete")

# 初始化组件
@app.on_event("startup")
async def startup_event():
    """应用启动时初始化组件"""
    global nlp_processor, code_generator, vscode_integration, fhir_client
    
    print("正在初始化医学NLP Agent系统...")
    
    # 初始化NLP处理器
    nlp_processor = NLPProcessor()
    
    # 初始化代码生成器
    code_generator = CodeGenerator()
    
    # 初始化VSCode集成
    vscode_integration = VSCodeIntegration()
    
    # 初始化FHIR客户端
    fhir_client = FHIRClient(base_url="http://localhost:3456/api/fhir/baseDstu3")
    
    # 测试FHIR服务器连接
    try:
        is_connected = await fhir_client.test_connection()
        if is_connected:
            print("✓ FHIR服务器连接成功")
        else:
            print("⚠ FHIR服务器连接失败，部分功能可能受限")
    except Exception as e:
        print(f"⚠ FHIR服务器连接测试失败: {e}")
    
    print("医学NLP Agent系统初始化完成")

# API端点
@app.get("/")
async def root():
    """根端点，返回系统信息"""
    return {
        "system": "医学NLP代码自动生成Agent系统",
        "version": "1.0.0",
        "status": "运行中",
        "endpoints": {
            "generate_code": "POST /api/generate-code",
            "execute_code": "POST /api/execute-code",
            "vscode_operations": "POST /api/vscode",
            "websocket": "WS /ws"
        }
    }

@app.get("/health")
async def health_check():
    """健康检查端点"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "components": {
            "nlp_processor": nlp_processor is not None,
            "code_generator": code_generator is not None,
            "vscode_integration": vscode_integration is not None,
            "fhir_client": fhir_client is not None
        }
    }

@app.post("/api/generate-code")
async def generate_code(request: ClinicalQuery):
    """
    根据临床筛选条件生成Python代码
    
    参数:
    - query: 自然语言描述的临床筛选条件
    - patient_id: 患者ID（可选）
    - case_reports: 临床报告数据（可选）
    - fhir_server: FHIR服务器地址（可选）
    
    返回:
    - 生成的Python代码和相关元数据
    """
    try:
        # 解析自然语言查询
        parsed_query = nlp_processor.parse_clinical_query(request.query)
        
        # 生成代码
        generated_code = code_generator.generate_code(
            query_type=parsed_query["type"],
            condition=parsed_query["condition"],
            patient_id=request.patient_id,
            fhir_server=request.fhir_server
        )
        
        # 生成文件路径
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_name = f"transformer_nlp_{timestamp}.py"
        file_path = str(project_root / "generated_code" / file_name)
        
        # 确保目录存在
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        # 保存代码到文件
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(generated_code)
        
        return {
            "success": True,
            "message": "代码生成成功",
            "data": {
                "code": generated_code,
                "file_path": file_path,
                "file_name": file_name,
                "query_type": parsed_query["type"],
                "condition": parsed_query["condition"],
                "timestamp": timestamp
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"代码生成失败: {str(e)}")

@app.post("/api/execute-code")
async def execute_code(request: CodeExecutionRequest):
    """
    执行生成的Python代码
    
    参数:
    - code: 要执行的Python代码
    - working_dir: 工作目录路径
    - patient_id: 患者ID
    - fhir_server: FHIR服务器地址
    
    返回:
    - 执行结果和FHIR Bundle
    """
    try:
        # 创建临时文件
        temp_file = Path(request.working_dir) / f"temp_exec_{uuid.uuid4().hex[:8]}.py"
        with open(temp_file, "w", encoding="utf-8") as f:
            f.write(request.code)
        
        # 执行代码
        import subprocess
        result = subprocess.run(
            [sys.executable, str(temp_file)],
            cwd=request.working_dir,
            capture_output=True,
            text=True,
            timeout=30  # 30秒超时
        )
        
        # 清理临时文件
        temp_file.unlink()
        
        # 解析输出
        output = result.stdout
        error = result.stderr
        
        # 尝试从输出中提取FHIR Bundle
        fhir_bundle = None
        try:
            # 查找JSON格式的输出
            import re
            json_match = re.search(r'(\{.*\})', output, re.DOTALL)
            if json_match:
                fhir_bundle = json.loads(json_match.group(1))
        except:
            pass
        
        return {
            "success": result.returncode == 0,
            "data": {
                "output": output,
                "error": error,
                "return_code": result.returncode,
                "fhir_bundle": fhir_bundle,
                "execution_time": datetime.now().isoformat()
            }
        }
        
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=408, detail="代码执行超时")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"代码执行失败: {str(e)}")

@app.post("/api/vscode")
async def vscode_operations(request: VSCodeFileRequest):
    """
    VSCode文件操作
    
    参数:
    - file_path: 文件路径
    - content: 文件内容（如为创建/更新）
    - action: 操作类型
    
    返回:
    - 操作结果
    """
    try:
        if request.action == "create":
            result = vscode_integration.create_file(request.file_path, request.content)
        elif request.action == "read":
            result = vscode_integration.read_file(request.file_path)
        elif request.action == "update":
            result = vscode_integration.update_file(request.file_path, request.content)
        elif request.action == "delete":
            result = vscode_integration.delete_file(request.file_path)
        elif request.action == "open":
            result = vscode_integration.open_in_vscode(request.file_path)
        else:
            raise HTTPException(status_code=400, detail="不支持的操作类型")
        
        return {
            "success": True,
            "action": request.action,
            "file_path": request.file_path,
            "result": result
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"VSCode操作失败: {str(e)}")

@app.get("/api/fhir/test")
async def test_fhir_connection():
    """测试FHIR服务器连接"""
    try:
        is_connected = await fhir_client.test_connection()
        return {
            "success": is_connected,
            "message": "FHIR服务器连接成功" if is_connected else "FHIR服务器连接失败",
            "server_url": fhir_client.base_url
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"FHIR连接测试失败: {str(e)}")

@app.get("/api/fhir/patients")
async def get_fhir_patients(limit: int = 10):
    """获取FHIR服务器中的患者列表"""
    try:
        patients = await fhir_client.get_patients(limit=limit)
        return {
            "success": True,
            "count": len(patients),
            "patients": patients
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取患者列表失败: {str(e)}")

# WebSocket端点
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket实时通信端点"""
    await manager.connect(websocket)
    try:
        while True:
            # 接收客户端消息
            data = await websocket.receive_text()
            message = json.loads(data)
            
            # 处理不同类型的消息
            message_type = message.get("type")
            
            if message_type == "generate_code":
                # 生成代码请求
                query = message.get("query", "")
                response = await generate_code(ClinicalQuery(query=query))
                await websocket.send_text(json.dumps({
                    "type": "code_generated",
                    "data": response
                }))
                
            elif message_type == "execute_code":
                # 执行代码请求
                code = message.get("code", "")
                working_dir = message.get("working_dir", str(project_root))
                response = await execute_code(CodeExecutionRequest(
                    code=code,
                    working_dir=working_dir,
                    patient_id=message.get("patient_id", "test-patient-123")
                ))
                await websocket.send_text(json.dumps({
                    "type": "execution_result",
                    "data": response
                }))
                
            elif message_type == "open_in_vscode":
                # 在VSCode中打开文件
                file_path = message.get("file_path", "")
                response = await vscode_operations(VSCodeFileRequest(
                    file_path=file_path,
                    action="open"
                ))
                await websocket.send_text(json.dumps({
                    "type": "vscode_opened",
                    "data": response
                }))
                
            else:
                # 未知消息类型
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": f"未知的消息类型: {message_type}"
                }))
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        await websocket.send_text(json.dumps({
            "type": "error",
            "message": f"WebSocket错误: {str(e)}"
        }))
        manager.disconnect(websocket)

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )