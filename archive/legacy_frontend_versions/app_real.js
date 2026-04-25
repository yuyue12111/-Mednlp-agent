/**
 * 医学NLP代码自动生成Agent - 前端交互逻辑
 * 与后端API通信，实现代码生成和执行功能
 */

// 后端API基础URL
const API_BASE_URL = 'http://localhost:5000';

// 全局状态
let currentCodeId = null;
let generatedCode = null;

// DOM元素
const apiStatusElement = document.getElementById('apiStatus');
const problemTypeElement = document.getElementById('problemType');
const clinicalQueryElement = document.getElementById('clinicalQuery');
const emrDataElement = document.getElementById('emrData');
const generateCodeBtn = document.getElementById('generateCodeBtn');
const executeCodeBtn = document.getElementById('executeCodeBtn');
const loadExampleBtn = document.getElementById('loadExampleBtn');
const codeOutputElement = document.getElementById('codeOutput');
const resultOutputElement = document.getElementById('resultOutput');
const messageContainer = document.getElementById('messageContainer');

/**
 * 显示消息提示
 */
function showMessage(type, text) {
    const message = document.createElement('div');
    message.className = `message message-${type}`;
    
    const icon = document.createElement('i');
    icon.className = `fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-circle' : 'info-circle'}`;
    
    const textSpan = document.createElement('span');
    textSpan.textContent = text;
    
    message.appendChild(icon);
    message.appendChild(textSpan);
    
    messageContainer.appendChild(message);
    
    // 3秒后自动移除
    setTimeout(() => {
        message.remove();
    }, 3000);
}

/**
 * 检查后端连接状态
 */
async function checkApiStatus() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/health`);
        if (response.ok) {
            apiStatusElement.className = 'status-indicator status-success';
            apiStatusElement.innerHTML = '<span class="status-dot"></span><span>后端连接正常</span>';
            return true;
        } else {
            apiStatusElement.className = 'status-indicator status-error';
            apiStatusElement.innerHTML = '<span class="status-dot"></span><span>后端连接失败</span>';
            return false;
        }
    } catch (error) {
        apiStatusElement.className = 'status-indicator status-error';
        apiStatusElement.innerHTML = '<span class="status-dot"></span><span>后端连接失败</span>';
        return false;
    }
}

/**
 * 加载示例数据
 */
function loadExampleData() {
    const problemType = problemTypeElement.value;
    
    let exampleData = '';
    
    switch (problemType) {
        case 'age':
            clinicalQueryElement.value = '年龄＜75岁';
            exampleData = `[
  {
    "text": "患者男性，65岁，因反复咳嗽、咳痰10年入院。",
    "timestamp": "2023-10-15T08:30:00Z",
    "topic": "主诉"
  },
  {
    "text": "患者基本信息：年龄68岁，性别男。",
    "timestamp": "2023-10-15T09:00:00Z",
    "topic": "基本信息"
  },
  {
    "text": "患者80岁，有高血压病史。",
    "timestamp": "2023-10-15T10:00:00Z",
    "topic": "既往史"
  }
]`;
            break;
            
        case 'smoking':
            clinicalQueryElement.value = '每日吸烟＞5支';
            exampleData = `[
  {
    "text": "患者吸烟20支/天，已有10年吸烟史。",
    "timestamp": "2023-10-15T08:30:00Z",
    "topic": "生活习惯"
  },
  {
    "text": "患者自述每日吸烟15支。",
    "timestamp": "2023-10-15T09:00:00Z",
    "topic": "个人史"
  },
  {
    "text": "患者不吸烟。",
    "timestamp": "2023-10-15T10:00:00Z",
    "topic": "吸烟史"
  }
]`;
            break;
            
        case 'surgery':
            clinicalQueryElement.value = '肛门手术患者';
            exampleData = `[
  {
    "text": "患者因痔疮行手术治疗。",
    "timestamp": "2023-10-15T08:30:00Z",
    "topic": "手术史"
  },
  {
    "text": "患者接受肛门瘘管切除术。",
    "timestamp": "2023-10-15T09:00:00Z",
    "topic": "治疗记录"
  }
]`;
            break;
    }
    
    emrDataElement.value = exampleData;
    showMessage('info', '已加载示例数据');
}

/**
 * 生成NLP代码
 */
async function generateCode() {
    // 验证输入
    const clinicalQuery = clinicalQueryElement.value.trim();
    if (!clinicalQuery) {
        showMessage('error', '请输入临床查询条件');
        return;
    }
    
    const problemType = problemTypeElement.value;
    
    // 解析病历数据
    let emrData = [];
    try {
        const emrText = emrDataElement.value.trim();
        if (emrText) {
            emrData = JSON.parse(emrText);
        }
    } catch (error) {
        showMessage('error', '病历数据格式错误，请检查JSON格式');
        return;
    }
    
    // 显示加载状态
    generateCodeBtn.disabled = true;
    generateCodeBtn.innerHTML = '<span class="loader"></span> 生成中...';
    
    try {
        // 调用API生成代码
        const response = await fetch(`${API_BASE_URL}/api/generate-code`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                clinical_query: clinicalQuery,
                problem_type: problemType,
                emr_data: emrData
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            // 保存生成的代码
            currentCodeId = result.code_id;
            generatedCode = result.code;
            
            // 显示生成的代码
            displayGeneratedCode(result.code, result.metadata);
            
            // 启用执行按钮
            executeCodeBtn.disabled = false;
            
            showMessage('success', '代码生成成功');
        } else {
            showMessage('error', `代码生成失败: ${result.error || '未知错误'}`);
        }
    } catch (error) {
        showMessage('error', `网络错误: ${error.message}`);
    } finally {
        // 恢复按钮状态
        generateCodeBtn.disabled = false;
        generateCodeBtn.innerHTML = '<i class="fas fa-code"></i> 生成代码';
    }
}

/**
 * 显示生成的代码
 */
function displayGeneratedCode(code, metadata) {
    const codeContent = document.createElement('pre');
    codeContent.textContent = code;
    
    codeOutputElement.innerHTML = '';
    codeOutputElement.appendChild(codeContent);
    
    // 显示元数据
    const metadataDiv = document.createElement('div');
    metadataDiv.className = 'result-container';
    metadataDiv.innerHTML = `
        <div class="result-item">
            <span class="result-key">临床查询:</span>
            <span class="result-value">${metadata.clinical_query}</span>
        </div>
        <div class="result-item">
            <span class="result-key">问题类型:</span>
            <span class="result-value">${metadata.problem_type}</span>
        </div>
        <div class="result-item">
            <span class="result-key">生成时间:</span>
            <span class="result-value">${new Date(metadata.generated_at).toLocaleString()}</span>
        </div>
        <div class="result-item">
            <span class="result-key">代码长度:</span>
            <span class="result-value">${metadata.code_length} 字符</span>
        </div>
    `;
    
    resultOutputElement.innerHTML = '';
    resultOutputElement.appendChild(metadataDiv);
}

/**
 * 执行生成的代码
 */
async function executeCode() {
    if (!currentCodeId && !generatedCode) {
        showMessage('error', '请先生成代码');
        return;
    }
    
    // 解析病历数据
    let caseReports = [];
    try {
        const emrText = emrDataElement.value.trim();
        if (emrText) {
            caseReports = JSON.parse(emrText);
        }
    } catch (error) {
        showMessage('error', '病历数据格式错误，请检查JSON格式');
        return;
    }
    
    // 显示加载状态
    executeCodeBtn.disabled = true;
    executeCodeBtn.innerHTML = '<span class="loader"></span> 执行中...';
    
    try {
        // 调用API执行代码
        const response = await fetch(`${API_BASE_URL}/api/execute-code`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                code_id: currentCodeId,
                patient_id: 'test-patient-123',
                case_reports: caseReports
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            // 显示执行结果
            displayExecutionResult(result.result);
            showMessage('success', '代码执行成功');
        } else {
            showMessage('error', `代码执行失败: ${result.error || '未知错误'}`);
        }
    } catch (error) {
        showMessage('error', `网络错误: ${error.message}`);
    } finally {
        // 恢复按钮状态
        executeCodeBtn.disabled = false;
        executeCodeBtn.innerHTML = '<i class="fas fa-play"></i> 执行代码';
    }
}

/**
 * 显示执行结果
 */
function displayExecutionResult(result) {
    const resultDiv = document.createElement('div');
    resultDiv.className = 'result-container';
    
    if (result.success) {
        // 显示FHIR Bundle
        if (result.bundle) {
            const bundle = result.bundle;
            
            let html = `
                <div class="result-item">
                    <span class="result-key">资源类型:</span>
                    <span class="result-value">${bundle.resourceType}</span>
                </div>
                <div class="result-item">
                    <span class="result-key">Bundle类型:</span>
                    <span class="result-value">${bundle.type}</span>
                </div>
                <div class="result-item">
                    <span class="result-key">资源总数:</span>
                    <span class="result-value">${bundle.total}</span>
                </div>
            `;
            
            // 显示每个资源
            if (bundle.entry && bundle.entry.length > 0) {
                html += '<div class="result-item"><strong>资源详情:</strong></div>';
                
                bundle.entry.forEach((entry, index) => {
                    const resource = entry.resource;
                    html += `
                        <div class="result-item" style="margin-left: 20px;">
                            <span class="result-key">资源 ${index + 1}:</span>
                            <span class="result-value">${resource.resourceType} - ${resource.id}</span>
                        </div>
                    `;
                    
                    // 显示资源具体内容
                    if (resource.valueQuantity) {
                        html += `
                            <div class="result-item" style="margin-left: 40px;">
                                <span class="result-key">数值:</span>
                                <span class="result-value">${resource.valueQuantity.value} ${resource.valueQuantity.unit}</span>
                            </div>
                        `;
                    }
                    
                    if (resource.valueCodeableConcept) {
                        const coding = resource.valueCodeableConcept.coding?.[0];
                        if (coding) {
                            html += `
                                <div class="result-item" style="margin-left: 40px;">
                                    <span class="result-key">编码:</span>
                                    <span class="result-value">${coding.display} (${coding.code})</span>
                                </div>
                            `;
                        }
                    }
                });
            }
            
            resultDiv.innerHTML = html;
        } else if (result.output) {
            // 显示原始输出
            resultDiv.innerHTML = `
                <div class="result-item">
                    <span class="result-key">执行输出:</span>
                    <pre style="white-space: pre-wrap; font-family: monospace; margin: 10px 0; padding: 10px; background: #f5f5f5; border-radius: 4px;">${result.output}</pre>
                </div>
            `;
        }
    } else {
        // 显示错误信息
        resultDiv.innerHTML = `
            <div class="result-item">
                <span class="result-key">执行失败:</span>
                <span class="result-value" style="color: #ff3b30;">${result.error || '未知错误'}</span>
            </div>
            ${result.traceback ? `
                <div class="result-item">
                    <span class="result-key">堆栈跟踪:</span>
                    <pre style="white-space: pre-wrap; font-family: monospace; margin: 10px 0; padding: 10px; background: #f5f5f5; border-radius: 4px; color: #ff3b30;">${result.traceback}</pre>
                </div>
            ` : ''}
        `;
    }
    
    resultOutputElement.innerHTML = '';
    resultOutputElement.appendChild(resultDiv);
}

/**
 * 初始化应用
 */
async function initApp() {
    // 检查API状态
    await checkApiStatus();
    
    // 设置事件监听器
    if (loadExampleBtn) {
        loadExampleBtn.addEventListener('click', loadExampleData);
    }
    
    if (generateCodeBtn) {
        generateCodeBtn.addEventListener('click', generateCode);
    }
    
    if (executeCodeBtn) {
        executeCodeBtn.addEventListener('click', executeCode);
        executeCodeBtn.disabled = true; // 初始禁用
    }
    
    // 问题类型变化时加载对应示例
    problemTypeElement.addEventListener('change', loadExampleData);
    
    // 初始加载示例数据
    loadExampleData();
    
    console.log('医学NLP代码自动生成Agent前端已初始化');
}

// 页面加载完成后初始化应用
document.addEventListener('DOMContentLoaded', initApp);