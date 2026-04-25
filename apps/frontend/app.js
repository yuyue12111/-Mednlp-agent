const API_BASE = "http://localhost:5000";
const EXAMPLES = window.FRONTEND_EXAMPLES || {};

const queryInput = document.getElementById("clinicalQuery");
const textInput = document.getElementById("clinicalText");
const exampleSelect = document.getElementById("exampleSelect");
const generationMode = document.getElementById("generationMode");
const loadExampleBtn = document.getElementById("loadExampleBtn");
const loadExampleHeroBtn = document.getElementById("loadExampleHeroBtn");
const generateBtn = document.getElementById("generateBtn");
const executeBtn = document.getElementById("executeBtn");
const codeOutput = document.getElementById("codeOutput");
const resultBody = document.getElementById("resultBody");
const resultStat = document.getElementById("resultStat");
const outputBadge = document.getElementById("outputBadge");
const inputStatus = document.getElementById("inputStatus");
const navStatus = document.getElementById("navStatus");
const navStatusText = document.getElementById("navStatusText");
const toastContainer = document.getElementById("toastContainer");
const preprocessBadge = document.getElementById("preprocessBadge");
const preprocessBody = document.getElementById("preprocessBody");
const preprocessMeta = document.getElementById("preprocessMeta");
const reviewSummary = document.getElementById("reviewSummary");
const agentTraceBody = document.getElementById("agentTraceBody");
const batchClinicalQuery = document.getElementById("batchClinicalQuery");
const batchGenerationMode = document.getElementById("batchGenerationMode");
const batchText = document.getElementById("batchText");
const loadBatchExampleBtn = document.getElementById("loadBatchExampleBtn");
const batchScreenBtn = document.getElementById("batchScreenBtn");
const batchStatus = document.getElementById("batchStatus");
const batchOutputBadge = document.getElementById("batchOutputBadge");
const batchSummary = document.getElementById("batchSummary");
const candidateList = document.getElementById("candidateList");
const candidateDetail = document.getElementById("candidateDetail");

const QUERY_TYPE_LABELS = {
    age: "年龄筛选",
    smoking: "吸烟筛选",
    surgery: "手术筛选",
    symptom: "症状筛选",
    diagnosis: "诊断筛选",
    organ: "器官功能筛选",
    alcohol: "饮酒筛选",
    unknown: "未识别",
};

const state = {
    currentCode: "",
    currentMetadata: null,
    currentPreprocessResult: null,
    batchResult: null,
    selectedCandidateId: null,
};

const BATCH_EXAMPLE_TEXT = `P001 患者A
主诉：患者因呕血3小时急诊入院。
既往史：患者有高血压病史10年，否认糖尿病病史。
个人史：患者吸烟30年，每日吸烟20支。
诊断：肝硬化合并食管胃底静脉曲张破裂出血。
手术史：患者5年前因胆囊结石行腹腔镜胆囊切除术。

P002 患者B
主诉：在例行体检中发现肝脏存在包块。
现病史：患者无腹痛腹胀，无恶心呕吐。
既往史：患者有2型糖尿病病史5年。
个人史：患者不吸烟，也不饮酒。
诊断：肝脏占位性质待查，2型糖尿病。

P003 患者C
主诉：患者因间断性肉眼血尿1月余入院。
既往史：患者有长期饮酒史，每日饮白酒约100ml。
个人史：患者吸烟20年，每日吸烟10支。
诊断：膀胱肿瘤，肌层浸润性膀胱尿路上皮癌。
手术史：患者10年前曾行痔疮手术。无其他手术史。

P004 患者D
主诉：患者因胸闷胸痛2小时急诊入院。
既往史：患者有冠心病病史5年，4年前曾行冠状动脉支架植入术。
个人史：患者曾吸烟30年，戒烟5年。
治疗史：患者3年前因肺癌接受放疗治疗。
诊断：急性心肌梗死，冠心病。`;

function showToast(type, message) {
    const toast = document.createElement("div");
    toast.className = `toast ${type}`;
    toast.textContent = message;
    toastContainer.appendChild(toast);

    window.setTimeout(() => {
        toast.remove();
    }, 3200);
}

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}

function formatQueryType(queryType) {
    return QUERY_TYPE_LABELS[queryType] || queryType || "未识别";
}

function getPatientId(result) {
    return result?.case_reports?.[0]?.patient_id || "P001";
}

function setButtonLoading(button, loadingText) {
    if (!button.dataset.originalText) {
        button.dataset.originalText = button.textContent;
    }

    button.textContent = loadingText;
    button.disabled = true;
}

function resetButton(button) {
    if (button.dataset.originalText) {
        button.textContent = button.dataset.originalText;
    }
    button.disabled = false;
}

function updateReviewSummary({ queryType = "-", codeLines = "-", matchCount = "-", resourceCount = "-" } = {}) {
    reviewSummary.innerHTML = `
        <article class="summary-card dark">
            <span class="summary-label light">查询类型</span>
            <strong class="summary-value light">${escapeHtml(String(queryType))}</strong>
        </article>
        <article class="summary-card dark">
            <span class="summary-label light">代码行数</span>
            <strong class="summary-value light">${escapeHtml(String(codeLines))}</strong>
        </article>
        <article class="summary-card dark">
            <span class="summary-label light">匹配 / 资源</span>
            <strong class="summary-value light">${escapeHtml(`${matchCount} / ${resourceCount}`)}</strong>
        </article>
    `;
}

function resetWorkspaceViews() {
    preprocessBadge.textContent = "未解析";
    preprocessMeta.innerHTML = `
        <article class="summary-card">
            <span class="summary-label">片段数</span>
            <strong class="summary-value">-</strong>
        </article>
        <article class="summary-card">
            <span class="summary-label">主题数</span>
            <strong class="summary-value">-</strong>
        </article>
        <article class="summary-card">
            <span class="summary-label">当前患者</span>
            <strong class="summary-value">P001</strong>
        </article>
    `;
    preprocessBody.innerHTML = '<div class="empty-note">点击“生成代码”后，这里会展示预处理后的主题分组和文本片段。</div>';

    codeOutput.innerHTML = "<code>点击“生成代码”后，这里会展示生成的 Python 代码。</code>";
    agentTraceBody.innerHTML = '<div class="empty-note dark">生成代码后，这里会展示检索、模型生成、静态校验、沙盒执行和修复记录。</div>';
    resultBody.innerHTML = '<div class="empty-note dark">等待执行...</div>';
    resultStat.textContent = "-";
    resultStat.className = "result-chip";
    outputBadge.textContent = "等待执行";
    executeBtn.disabled = true;

    updateReviewSummary();
}

function formatTraceStep(step) {
    const labels = {
        knowledge_retrieval: "知识检索",
        prompt_build: "Prompt构造",
        llm_generation: "模型生成",
        static_validation: "静态校验",
        sandbox_execution: "沙盒执行",
        template_generation: "模板生成",
        auto_fallback: "自动回退",
        agent_generation: "Agent生成",
    };
    return labels[step] || step || "步骤";
}

function renderAgentTrace(trace = [], examples = [], mode = "-") {
    const traceItems = trace.length
        ? trace.map((item) => `
            <article class="trace-item ${escapeHtml(item.status || "")}">
                <span class="trace-step">${escapeHtml(formatTraceStep(item.step))}</span>
                <span class="trace-status">${escapeHtml(item.status || "-")}</span>
                <p>${escapeHtml(item.message || "")}</p>
            </article>
        `).join("")
        : '<div class="empty-note dark">没有返回 Agent 工作流日志。</div>';

    const exampleItems = examples.length
        ? examples.map((example) => `
            <article class="retrieval-item">
                <strong>${escapeHtml(example.task_id || "")}</strong>
                <span>${escapeHtml(example.label || "")} · score ${escapeHtml(String(example.score ?? "-"))}</span>
                <p>${escapeHtml(example.question || "无问题文本")}</p>
            </article>
        `).join("")
        : '<div class="empty-note dark compact-note">本次没有检索样例，可能使用了模板兜底。</div>';

    agentTraceBody.innerHTML = `
        <div class="trace-mode">当前生成模式：${escapeHtml(mode || "-")}</div>
        <div class="trace-list">${traceItems}</div>
        <div class="retrieval-title">检索依据</div>
        <div class="retrieval-list">${exampleItems}</div>
    `;
}

function populateExampleOptions() {
    const entries = Object.entries(EXAMPLES);

    if (!entries.length) {
        exampleSelect.innerHTML = '<option value="">没有可用示例</option>';
        loadExampleBtn.disabled = true;
        loadExampleHeroBtn.disabled = true;
        return;
    }

    exampleSelect.innerHTML = entries
        .map(([key, example]) => `<option value="${escapeHtml(key)}">${escapeHtml(example.title)}</option>`)
        .join("");
}

function fillExample(key = exampleSelect.value, { shouldToast = true, shouldScroll = false } = {}) {
    const example = EXAMPLES[key];
    if (!example) {
        return;
    }

    exampleSelect.value = key;
    queryInput.value = example.query;
    textInput.value = example.text;

    state.currentCode = "";
    state.currentMetadata = null;
    state.currentPreprocessResult = null;
    inputStatus.textContent = "示例已载入";
    resetWorkspaceViews();

    if (shouldToast) {
        showToast("info", `已加载示例：${example.title}`);
    }

    if (shouldScroll) {
        document.querySelector("#workspace")?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
}

function updatePreprocessMeta(result = null) {
    const caseReports = result?.case_reports || [];
    const sections = result?.sections || {};
    const sectionCount = Object.keys(sections).length;
    const patientId = getPatientId(result);

    preprocessMeta.innerHTML = `
        <article class="summary-card">
            <span class="summary-label">片段数</span>
            <strong class="summary-value">${caseReports.length || "-"}</strong>
        </article>
        <article class="summary-card">
            <span class="summary-label">主题数</span>
            <strong class="summary-value">${sectionCount || "-"}</strong>
        </article>
        <article class="summary-card">
            <span class="summary-label">当前患者</span>
            <strong class="summary-value">${escapeHtml(patientId)}</strong>
        </article>
    `;
}

function renderPreprocessResult(result) {
    const caseReports = result?.case_reports || [];
    const sections = result?.sections || {};
    const sectionEntries = Object.entries(sections).sort((left, right) => right[1].length - left[1].length);

    preprocessBadge.textContent = caseReports.length ? "已解析" : "未解析";
    updatePreprocessMeta(result);

    if (!caseReports.length) {
        preprocessBody.innerHTML = '<div class="empty-note">没有可展示的预处理结果。</div>';
        return;
    }

    preprocessBody.innerHTML = sectionEntries
        .map(([topic, reports]) => {
            const items = reports
                .map((report) => {
                    const indexText = Number.isFinite(report.original_index) ? `片段 ${report.original_index + 1}` : "片段";

                    return `
                        <article class="preview-item">
                            <div class="preview-item-text">${escapeHtml(report.text || "")}</div>
                            <div class="preview-item-meta">${escapeHtml(indexText)} · ${escapeHtml(report.patient_id || "P001")}</div>
                        </article>
                    `;
                })
                .join("");

            return `
                <section class="preview-group">
                    <div class="preview-group-head">
                        <span class="preview-topic">${escapeHtml(topic)}</span>
                        <span class="preview-count">${reports.length} 条</span>
                    </div>
                    ${items}
                </section>
            `;
        })
        .join("");
}

function renderBundleResult(bundle, summary = {}) {
    const entries = Array.isArray(bundle?.entry) ? bundle.entry : [];
    const summaryResourceCount = Number(summary.total_resources);
    const bundleTotal = Number(bundle?.total);
    const positiveCount =
        Number.isFinite(summary.positive_matches)
            ? summary.positive_matches
            : entries.filter((entry) => entry.resource?.interpretation?.[0]?.coding?.[0]?.code === "POS").length;
    const resourceCount =
        summaryResourceCount > 0
            ? summaryResourceCount
            : bundleTotal > 0
                ? bundleTotal
                : entries.length;

    resultStat.textContent = `${positiveCount} POS`;
    resultStat.className = `result-chip ${positiveCount > 0 ? "positive" : "negative"}`;
    outputBadge.textContent = `已执行 · ${resourceCount} 个资源`;

    updateReviewSummary({
        queryType: formatQueryType(state.currentMetadata?.query_type),
        codeLines: state.currentMetadata?.code_lines || "-",
        matchCount: positiveCount,
        resourceCount,
    });

    if (!entries.length) {
        resultBody.innerHTML = '<div class="empty-note dark">执行完成，但没有提取到可展示的资源。</div>';
        return;
    }

    resultBody.innerHTML = entries
        .map((entry, index) => {
            const resource = entry.resource || {};
            const status = resource.interpretation?.[0]?.coding?.[0]?.code || "N/A";
            const topic =
                resource.note?.[0]?.text ||
                resource.code?.text ||
                resource.subject?.reference ||
                `${resource.resourceType || "Resource"} ${index + 1}`;
            const divText = (resource.text?.div || "").replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim();
            const value =
                resource.valueQuantity?.value ??
                resource.valueString ??
                resource.valueCodeableConcept?.coding?.[0]?.display ??
                "无";

            return `
                <article class="result-card">
                    <div class="result-card-header">
                        <span class="result-topic">${escapeHtml(topic)}</span>
                        <span class="result-status ${status === "POS" ? "pos" : "neg"}">${escapeHtml(status)}</span>
                    </div>
                    <div class="result-text">${escapeHtml(divText || "无可展示文本")}</div>
                    <div class="result-detail">值：${escapeHtml(String(value))}</div>
                </article>
            `;
        })
        .join("");
}

function updateBatchSummary(summary = {}, generationMode = "-") {
    batchSummary.innerHTML = `
        <article class="summary-card dark">
            <span class="summary-label light">候选患者</span>
            <strong class="summary-value light">${escapeHtml(String(summary.total_patients ?? "-"))}</strong>
        </article>
        <article class="summary-card dark">
            <span class="summary-label light">命中人数</span>
            <strong class="summary-value light">${escapeHtml(String(summary.matched_patients ?? "-"))}</strong>
        </article>
        <article class="summary-card dark">
            <span class="summary-label light">生成模式</span>
            <strong class="summary-value light">${escapeHtml(generationMode || "-")}</strong>
        </article>
    `;
}

function renderCandidateDetail(candidate) {
    if (!candidate) {
        candidateDetail.innerHTML = '<div class="empty-note dark">选择候选人后，这里会展示匹配证据和 FHIR Bundle。</div>';
        return;
    }

    const evidenceHtml = (candidate.evidence || [])
        .map((item, index) => `
            <article class="candidate-evidence">
                <strong>证据 ${index + 1} · ${escapeHtml(item.topic || item.resource_type || "匹配资源")}</strong>
                <p>${escapeHtml(item.text || "无证据文本")}</p>
                <p>原因：${escapeHtml(item.reason || "无")}</p>
                <p>值：${escapeHtml(String(item.value ?? "无"))}</p>
            </article>
        `)
        .join("");

    candidateDetail.innerHTML = `
        <article class="candidate-evidence">
            <strong>${escapeHtml(candidate.patient_id)} · ${escapeHtml(candidate.patient_name || "候选患者")}</strong>
            <p>匹配资源数：${escapeHtml(String(candidate.positive_matches || 0))}</p>
        </article>
        ${evidenceHtml || '<div class="empty-note dark">没有可展示的匹配证据。</div>'}
        <pre class="candidate-json">${escapeHtml(JSON.stringify(candidate.bundle || {}, null, 2))}</pre>
    `;
}

function renderBatchResult(payload) {
    state.batchResult = payload;
    const candidates = payload.candidates || [];
    updateBatchSummary(payload.summary || {}, payload.generation_mode || "-");
    batchOutputBadge.textContent = `完成 · 命中 ${payload.summary?.matched_patients ?? 0} 名`;

    if (!candidates.length) {
        candidateList.innerHTML = '<div class="empty-note dark">没有筛选出符合条件的候选人。</div>';
        renderCandidateDetail(null);
        return;
    }

    state.selectedCandidateId = candidates[0].patient_id;
    candidateList.innerHTML = candidates
        .map((candidate) => `
            <button class="candidate-card ${candidate.patient_id === state.selectedCandidateId ? "active" : ""}" type="button" data-patient-id="${escapeHtml(candidate.patient_id)}">
                <strong>${escapeHtml(candidate.patient_id)} · ${escapeHtml(candidate.patient_name || "候选患者")}</strong>
                <span>匹配 ${escapeHtml(String(candidate.positive_matches || 0))} 条证据 / 资源 ${escapeHtml(String(candidate.total_resources || 0))}</span>
                <span>${escapeHtml(candidate.evidence?.[0]?.text || "点击查看详情")}</span>
            </button>
        `)
        .join("");

    candidateList.querySelectorAll("[data-patient-id]").forEach((button) => {
        button.addEventListener("click", () => {
            state.selectedCandidateId = button.dataset.patientId;
            candidateList.querySelectorAll(".candidate-card").forEach((item) => item.classList.remove("active"));
            button.classList.add("active");
            renderCandidateDetail(candidates.find((candidate) => candidate.patient_id === state.selectedCandidateId));
        });
    });

    renderCandidateDetail(candidates[0]);
}

function loadBatchExample() {
    batchClinicalQuery.value = "肛门手术患者";
    batchText.value = BATCH_EXAMPLE_TEXT;
    batchStatus.textContent = "批量示例已载入";
    batchOutputBadge.textContent = "等待筛选";
    updateBatchSummary();
    candidateList.innerHTML = '<div class="empty-note dark">筛选后这里会展示符合条件的候选人。</div>';
    candidateDetail.innerHTML = '<div class="empty-note dark">选择候选人后，这里会展示匹配证据和 FHIR Bundle。</div>';
    showToast("info", "已加载 4 名候选患者的批量示例。");
}

async function screenBatchCandidates() {
    const clinicalQuery = batchClinicalQuery.value.trim();
    const rawBatchText = batchText.value.trim();

    if (!clinicalQuery) {
        showToast("error", "请输入批量筛选条件。");
        return;
    }
    if (!rawBatchText) {
        showToast("error", "请输入或加载多患者病历文本。");
        return;
    }

    batchStatus.textContent = "筛选中";
    batchOutputBadge.textContent = "批量执行中";
    candidateList.innerHTML = '<div class="empty-note dark">正在生成代码并筛选候选人...</div>';
    candidateDetail.innerHTML = '<div class="empty-note dark">等待批量筛选结果...</div>';
    setButtonLoading(batchScreenBtn, "筛选中...");

    try {
        const payload = await requestJson(`${API_BASE}/api/batch-screen-candidates`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({
                clinical_query: clinicalQuery,
                raw_batch_text: rawBatchText,
                mode: batchGenerationMode?.value || "auto",
            }),
        });

        if (!payload.success) {
            throw new Error(payload.error || "批量筛选失败");
        }

        batchStatus.textContent = "筛选完成";
        renderBatchResult(payload);
        showToast("success", payload.message || "批量筛选完成。");
    } catch (error) {
        batchStatus.textContent = "筛选失败";
        batchOutputBadge.textContent = "筛选失败";
        candidateList.innerHTML = `<div class="empty-note dark">${escapeHtml(error.message || "批量筛选失败")}</div>`;
        candidateDetail.innerHTML = '<div class="empty-note dark">没有可展示的FHIR详情。</div>';
        showToast("error", error.message || "批量筛选失败");
    } finally {
        resetButton(batchScreenBtn);
    }
}

async function requestJson(url, options = {}) {
    const response = await fetch(url, options);
    let payload = null;

    try {
        payload = await response.json();
    } catch (error) {
        throw new Error(`接口返回不是合法 JSON：${error.message}`);
    }

    if (!response.ok) {
        throw new Error(payload?.error || payload?.message || `请求失败 (${response.status})`);
    }

    return payload;
}

async function checkBackend() {
    try {
        await requestJson(`${API_BASE}/api/health`);
        navStatus.classList.remove("error");
        navStatus.classList.add("connected");
        navStatusText.textContent = "后端已连接";
        return true;
    } catch (error) {
        navStatus.classList.remove("connected");
        navStatus.classList.add("error");
        navStatusText.textContent = "后端未连接";
        return false;
    }
}

async function preprocessClinicalText() {
    const text = textInput.value.trim();
    if (!text) {
        throw new Error("请输入临床文本后再进行预处理。");
    }

    preprocessBadge.textContent = "解析中";

    const payload = await requestJson(`${API_BASE}/api/preprocess`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({
            text,
            patient_id: "P001",
        }),
    });

    if (!payload.success) {
        throw new Error(payload.error || "文本预处理失败");
    }

    state.currentPreprocessResult = payload.result;
    renderPreprocessResult(payload.result);
    return payload.result.case_reports || [];
}

async function generateCode() {
    const query = queryInput.value.trim();
    const text = textInput.value.trim();

    if (!query) {
        showToast("error", "请输入筛选条件。");
        return;
    }

    if (!text) {
        showToast("error", "请输入临床文本。");
        return;
    }

    state.currentCode = "";
    state.currentMetadata = null;
    inputStatus.textContent = "生成中";
    outputBadge.textContent = "等待执行";
    resultStat.textContent = "-";
    resultStat.className = "result-chip";
    resultBody.innerHTML = '<div class="empty-note dark">正在等待执行结果...</div>';
    updateReviewSummary({
        queryType: "分析中",
        codeLines: "-",
        matchCount: "-",
        resourceCount: "-",
    });

    setButtonLoading(generateBtn, "生成中...");

    try {
        const caseReports = await preprocessClinicalText();
        const payload = await requestJson(`${API_BASE}/api/generate-code`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({
                clinical_query: query,
                emr_data: caseReports,
                case_reports: caseReports,
                patient_id: "P001",
                mode: generationMode?.value || "auto",
            }),
        });

        if (!payload.success) {
            throw new Error(payload.error || "代码生成失败");
        }

        state.currentCode = payload.code || "";
        state.currentMetadata = payload.metadata || {};

        codeOutput.innerHTML = `<code>${escapeHtml(state.currentCode)}</code>`;
        renderAgentTrace(payload.generation_trace || [], payload.retrieved_examples || [], payload.generation_mode || "template");
        executeBtn.disabled = false;
        inputStatus.textContent = "代码已生成";
        outputBadge.textContent = `${payload.generation_mode || "template"} · 代码已生成`;
        resultBody.innerHTML = '<div class="empty-note dark">代码已生成，点击“执行代码”查看 FHIR Bundle 结果。</div>';

        updateReviewSummary({
            queryType: formatQueryType(payload.metadata?.query_type),
            codeLines: payload.metadata?.code_lines || "-",
            matchCount: "-",
            resourceCount: "-",
        });

        showToast("success", `代码生成成功，模式：${payload.generation_mode || "template"}，共 ${payload.metadata?.code_lines || 0} 行。`);
    } catch (error) {
        inputStatus.textContent = "生成失败";
        executeBtn.disabled = true;
        showToast("error", error.message || "生成失败");
    } finally {
        resetButton(generateBtn);
    }
}

async function executeCode() {
    if (!state.currentCode) {
        showToast("error", "请先生成代码。");
        return;
    }

    outputBadge.textContent = "执行中";
    setButtonLoading(executeBtn, "执行中...");

    try {
        const caseReports = state.currentPreprocessResult?.case_reports?.length
            ? state.currentPreprocessResult.case_reports
            : await preprocessClinicalText();

        const payload = await requestJson(`${API_BASE}/api/execute-code`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({
                code: state.currentCode,
                case_reports: caseReports,
                patient_id: "P001",
            }),
        });

        if (!payload.success) {
            throw new Error(payload.error || "代码执行失败");
        }

        renderBundleResult(payload.result, payload.summary || {});
        showToast("success", payload.message || "代码执行成功。");
    } catch (error) {
        outputBadge.textContent = "执行失败";
        resultStat.textContent = "ERR";
        resultStat.className = "result-chip negative";
        resultBody.innerHTML = `<div class="empty-note dark">${escapeHtml(error.message || "执行失败")}</div>`;
        updateReviewSummary({
            queryType: formatQueryType(state.currentMetadata?.query_type),
            codeLines: state.currentMetadata?.code_lines || "-",
            matchCount: "ERR",
            resourceCount: "ERR",
        });
        showToast("error", error.message || "执行失败");
    } finally {
        resetButton(executeBtn);
    }
}

function bindScrollButtons() {
    document.querySelectorAll("[data-scroll-target]").forEach((button) => {
        button.addEventListener("click", () => {
            const target = document.querySelector(button.dataset.scrollTarget);
            target?.scrollIntoView({ behavior: "smooth", block: "start" });
        });
    });
}

function initPage() {
    populateExampleOptions();
    resetWorkspaceViews();

    if (exampleSelect.options.length) {
        fillExample(exampleSelect.value, { shouldToast: false });
    }

    loadExampleBtn.addEventListener("click", () => fillExample());
    loadExampleHeroBtn.addEventListener("click", () => fillExample(exampleSelect.value, { shouldToast: true, shouldScroll: true }));
    exampleSelect.addEventListener("change", () => fillExample(exampleSelect.value, { shouldToast: false }));
    generateBtn.addEventListener("click", generateCode);
    executeBtn.addEventListener("click", executeCode);
    loadBatchExampleBtn?.addEventListener("click", loadBatchExample);
    batchScreenBtn?.addEventListener("click", screenBatchCandidates);
    if (batchText && !batchText.value.trim()) {
        batchText.value = BATCH_EXAMPLE_TEXT;
    }

    bindScrollButtons();
    checkBackend();
    window.setInterval(checkBackend, 30000);
}

initPage();
