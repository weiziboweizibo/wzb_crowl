/* SENTINEL-OSINT 情报检索系统前端应用
 * React 18 + xyflow（@xyflow/react UMD），Babel 浏览器内转译
 * 极简浅色系单页应用：左侧工具栏 + 中间画布 + 右侧详情面板
 */
(function () {
  "use strict";

  var React = window.React;
  var ReactDOM = window.ReactDOM;
  var RF = window.ReactFlow; // xyflow UMD 全局
  var useState = React.useState;
  var useEffect = React.useEffect;
  var useCallback = React.useCallback;
  var useMemo = React.useMemo;
  var useRef = React.useRef;

  // ============================================
  // 配置
  // ============================================
  var API_KEY = "password";
  var CASE_ID = "default";

  // 后端实际使用 Authorization: Bearer 认证；同时附带 X-Case-ID 便于案件追踪
  function apiFetch(path, options) {
    options = options || {};
    var headers = Object.assign(
      {
        "Content-Type": "application/json",
        Authorization: "Bearer " + API_KEY,
        "X-Case-ID": CASE_ID,
      },
      options.headers || {}
    );
    return fetch(path, Object.assign({}, options, { headers: headers })).then(function (resp) {
      if (!resp.ok) {
        return resp.json().then(
          function (body) {
            throw new Error((body && body.detail) || resp.statusText || "请求失败 " + resp.status);
          },
          function () {
            throw new Error("请求失败 " + resp.status);
          }
        );
      }
      return resp.json();
    });
  }

  // ============================================
  // 简易 Markdown → HTML 渲染
  // ============================================
  function escapeHtml(s) {
    return String(s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  function renderMarkdown(md) {
    if (!md) return "";
    var html = escapeHtml(md);

    // 代码块 ```
    html = html.replace(/```([\s\S]*?)```/g, function (_m, code) {
      return "<pre><code>" + code.trim() + "</code></pre>";
    });

    // 标题
    html = html.replace(/^### (.+)$/gm, "<h3>$1</h3>");
    html = html.replace(/^## (.+)$/gm, "<h2>$1</h2>");
    html = html.replace(/^# (.+)$/gm, "<h1>$1</h1>");

    // 引用
    html = html.replace(/^&gt; (.+)$/gm, "<blockquote>$1</blockquote>");

    // 粗体 + 斜体
    html = html.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
    html = html.replace(/(^|[^*])\*([^*]+?)\*(?!\*)/g, "$1<em>$2</em>");

    // 行内代码
    html = html.replace(/`(.+?)`/g, "<code>$1</code>");

    // 链接
    html = html.replace(
      /\[([^\]]+)\]\(([^)\s]+)\)/g,
      '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>'
    );

    // 无序列表
    html = html.replace(/((?:^[-*] .+$\n?)+)/gm, function (_m, list) {
      var items = list
        .trim()
        .split("\n")
        .map(function (line) {
          return "<li>" + line.replace(/^[-*] /, "") + "</li>";
        })
        .join("");
      return "<ul>" + items + "</ul>";
    });

    // 有序列表
    html = html.replace(/((?:^\d+\. .+$\n?)+)/gm, function (_m, list) {
      var items = list
        .trim()
        .split("\n")
        .map(function (line) {
          return "<li>" + line.replace(/^\d+\. /, "") + "</li>";
        })
        .join("");
      return "<ol>" + items + "</ol>";
    });

    // 段落
    var blocks = html.split(/\n{2,}/);
    html = blocks
      .map(function (block) {
        var t = block.trim();
        if (!t) return "";
        if (/^<(h[1-3]|ul|ol|pre|blockquote)/.test(t)) return t;
        return "<p>" + t.replace(/\n/g, "<br/>") + "</p>";
      })
      .join("\n");

    return html;
  }

  // ============================================
  // 从 InvestigationReport 生成 xyflow 节点和边
  // ============================================
  var AGENT_NODE_TYPE = {
    username: "username",
    email: "email",
    domain: "domain",
    face: "face",
    clearweb: "clearweb",
  };

  var AGENT_LABEL = {
    username: "账号线",
    email: "邮箱线",
    domain: "域名线",
    face: "人脸线",
    clearweb: "清网线",
  };

  function buildNodes(report) {
    var nodes = [];
    var edges = [];
    if (!report) return { nodes: nodes, edges: edges };

    var brief = report.brief || {};
    var subResults = report.sub_results || {};
    var centerName = brief.name || report.query || "未知目标";
    var centerId = "node-center";
    var centerX = 500;
    var centerY = 320;

    // 中心 person 节点
    nodes.push({
      id: centerId,
      type: "osint",
      position: { x: centerX - 90, y: centerY - 40 },
      data: {
        nodeType: "person",
        kind: "brief",
        label: centerName,
        meta: brief.target_type || "person",
        detail: brief,
        report: report,
      },
    });

    // Sub-agent 节点（环形布局）
    var agentNames = Object.keys(subResults);
    var radius = 260;
    agentNames.forEach(function (agentName, idx) {
      var angle = (idx / Math.max(agentNames.length, 1)) * 2 * Math.PI - Math.PI / 2;
      var ax = centerX + radius * Math.cos(angle);
      var ay = centerY + radius * Math.sin(angle);
      var result = subResults[agentName] || {};
      var nodeId = "node-" + agentName;
      var nodeType = AGENT_NODE_TYPE[agentName] || "clearweb";
      var statusBadge = result.status === "success" ? "✓" : result.status === "partial" ? "◐" : "✕";

      nodes.push({
        id: nodeId,
        type: "osint",
        position: { x: ax - 80, y: ay - 30 },
        data: {
          nodeType: nodeType,
          kind: "agent",
          agentName: agentName,
          label: AGENT_LABEL[agentName] || agentName,
          meta: statusBadge + " " + (result.status || "unknown"),
          detail: result,
        },
      });

      edges.push({
        id: "e-" + centerId + "-" + nodeId,
        source: centerId,
        target: nodeId,
        animated: result.status === "running",
      });

      // 为每个 raw_finding 生成子节点（最多 5 个）
      var findings = result.raw_findings || [];
      findings.slice(0, 5).forEach(function (finding, fIdx) {
        var fId = "node-" + agentName + "-f" + fIdx;
        var fAngle = angle + (fIdx - 2) * 0.22;
        var fRadius = 170;
        var fx = ax + fRadius * Math.cos(fAngle);
        var fy = ay + fRadius * Math.sin(fAngle);

        var fType = "clearweb";
        if (agentName === "username") fType = "username";
        else if (agentName === "email") fType = "leak";
        else if (agentName === "domain") fType = "domain";
        else if (agentName === "face") fType = "face";

        var fLabel =
          finding.site ||
          finding.platform ||
          finding.title ||
          finding.url ||
          finding.value ||
          finding.email ||
          (typeof finding === "string" ? finding : JSON.stringify(finding).slice(0, 28));

        nodes.push({
          id: fId,
          type: "osint",
          position: { x: fx - 70, y: fy - 20 },
          data: {
            nodeType: fType,
            kind: "finding",
            agentName: agentName,
            label: String(fLabel).slice(0, 40),
            meta: finding.engine || finding.status || "",
            detail: finding,
          },
        });

        edges.push({
          id: "e-" + nodeId + "-" + fId,
          source: nodeId,
          target: fId,
        });
      });
    });

    return { nodes: nodes, edges: edges };
  }

  // ============================================
  // 时间格式化
  // ============================================
  function fmtTime(ts) {
    if (!ts) return "-";
    var d = new Date(ts * 1000);
    var pad = function (n) {
      return n < 10 ? "0" + n : "" + n;
    };
    return (
      d.getFullYear() +
      "-" +
      pad(d.getMonth() + 1) +
      "-" +
      pad(d.getDate()) +
      " " +
      pad(d.getHours()) +
      ":" +
      pad(d.getMinutes())
    );
  }

  function fmtDuration(ms) {
    if (!ms) return "-";
    if (ms < 1000) return ms + "ms";
    return (ms / 1000).toFixed(1) + "s";
  }

  function statusBadgeClass(status) {
    if (status === "success" || status === "completed" || status === "ok") return "badge-success";
    if (status === "partial" || status === "running" || status === "pending") return "badge-warning";
    return "badge-danger";
  }

  function dotClass(available) {
    return available ? "ok" : "err";
  }

  // ============================================
  // 自定义节点组件
  // ============================================
  function OsintNode(props) {
    var data = props.data || {};
    var selected = props.selected;
    var nodeType = data.nodeType || "clearweb";
    var meta = data.meta;
    var onNodeClick = data.onNodeClick;

    var handleClick = useCallback(
      function (e) {
        e.stopPropagation();
        if (onNodeClick) onNodeClick(data);
      },
      [data, onNodeClick]
    );

    return React.createElement(
      "div",
      {
        className:
          "osint-node node-" + nodeType + (selected ? " selected" : ""),
        onClick: handleClick,
      },
      React.createElement(
        RF.Handle,
        { type: "target", position: RF.Position.Top, style: { opacity: 0 } }
      ),
      React.createElement("div", { className: "node-type-label" }, nodeType),
      React.createElement("div", { className: "node-title" }, data.label),
      meta
        ? React.createElement("div", { className: "node-meta" }, meta)
        : null,
      React.createElement(
        RF.Handle,
        { type: "source", position: RF.Position.Bottom, style: { opacity: 0 } }
      )
    );
  }

  var nodeTypes = { osint: OsintNode };

  // ============================================
  // 调查表单组件
  // ============================================
  function InvestigationForm(props) {
    var query = props.query;
    var setQuery = props.setQuery;
    var targetType = props.targetType;
    var setTargetType = props.setTargetType;
    var authorized = props.authorized;
    var setAuthorized = props.setAuthorized;
    var onSubmit = props.onSubmit;
    var loading = props.loading;

    var handleSubmit = useCallback(
      function (e) {
        e.preventDefault();
        if (!query.trim() || loading) return;
        onSubmit();
      },
      [query, loading, onSubmit]
    );

    return React.createElement(
      "form",
      { onSubmit: handleSubmit, style: { display: "flex", flexDirection: "column", gap: "10px" } },
      React.createElement(
        "div",
        { className: "form-group" },
        React.createElement("label", null, "查询内容"),
        React.createElement("textarea", {
          className: "input",
          placeholder: "输入用户名 / 邮箱 / 域名 / 姓名...",
          value: query,
          onChange: function (e) {
            setQuery(e.target.value);
          },
          rows: 3,
          style: { minHeight: "70px" },
        })
      ),
      React.createElement(
        "div",
        { className: "form-group" },
        React.createElement("label", null, "目标类型"),
        React.createElement(
          "select",
          {
            className: "select",
            value: targetType,
            onChange: function (e) {
              setTargetType(e.target.value);
            },
          },
          React.createElement("option", { value: "person" }, "人物 (Person)"),
          React.createElement("option", { value: "organization" }, "组织 (Organization)"),
          React.createElement("option", { value: "event" }, "事件 (Event)"),
          React.createElement("option", { value: "asset" }, "资产 (Asset)")
        )
      ),
      React.createElement(
        "label",
        {
          style: {
            display: "flex",
            alignItems: "center",
            gap: "6px",
            fontSize: "12px",
            color: "var(--color-text-secondary)",
            cursor: "pointer",
          },
        },
        React.createElement("input", {
          type: "checkbox",
          checked: authorized,
          onChange: function (e) {
            setAuthorized(e.target.checked);
          },
          style: { cursor: "pointer" },
        }),
        "已获得合法授权"
      ),
      React.createElement(
        "button",
        {
          type: "submit",
          className: "btn btn-primary btn-block",
          disabled: !query.trim() || loading || !authorized,
        },
        loading
          ? React.createElement(
              React.Fragment,
              null,
              React.createElement("span", { className: "spinner" }),
              " 调查中..."
            )
          : "开始调查"
      )
    );
  }

  // ============================================
  // 工具列表组件
  // ============================================
  function ToolList(props) {
    var tools = props.tools || [];
    if (!tools.length) {
      return React.createElement(
        "div",
        { className: "tool-list" },
        React.createElement("div", { style: { fontSize: "11px", color: "var(--color-text-secondary)" } }, "加载中...")
      );
    }
    return React.createElement(
      "div",
      { className: "tool-list" },
      tools.map(function (tool) {
        return React.createElement(
          "div",
          { key: tool.name, className: "tool-item" },
          React.createElement(
            "div",
            null,
            React.createElement("div", { className: "name" }, tool.name),
            React.createElement("div", { className: "tool-desc" }, tool.description)
          ),
          React.createElement("span", {
            className: "status-dot " + dotClass(tool.available),
            title: tool.available ? "可用" : "不可用",
          })
        );
      })
    );
  }

  // ============================================
  // 系统信息组件
  // ============================================
  function SystemInfo(props) {
    var info = props.info || {};
    var health = props.health || {};
    return React.createElement(
      "div",
      { className: "info-list" },
      React.createElement(
        "div",
        { className: "info-row" },
        React.createElement("span", { className: "label" }, "版本"),
        React.createElement("span", { className: "value" }, info.version || "-")
      ),
      React.createElement(
        "div",
        { className: "info-row" },
        React.createElement("span", { className: "label" }, "工具数"),
        React.createElement("span", { className: "value" }, info.tools_count != null ? info.tools_count : "-")
      ),
      React.createElement(
        "div",
        { className: "info-row" },
        React.createElement("span", { className: "label" }, "Agent 数"),
        React.createElement("span", { className: "value" }, info.agents_count != null ? info.agents_count : "-")
      ),
      React.createElement(
        "div",
        { className: "info-row" },
        React.createElement("span", { className: "label" }, "SearXNG"),
        React.createElement(
          "span",
          { className: "status-badge" },
          React.createElement("span", { className: "status-dot " + dotClass(health.searxng_ok) }),
          health.searxng_ok ? "在线" : "离线"
        )
      ),
      React.createElement(
        "div",
        { className: "info-row" },
        React.createElement("span", { className: "label" }, "数据库"),
        React.createElement(
          "span",
          { className: "status-badge" },
          React.createElement("span", { className: "status-dot " + dotClass(health.db_ok) }),
          health.db_ok ? "正常" : "异常"
        )
      )
    );
  }

  // ============================================
  // 画布组件
  // ============================================
  function FlowCanvas(props) {
    var report = props.report;
    var onSelectNode = props.onSelectNode;
    var loading = props.loading;

    var built = useMemo(
      function () {
        var r = buildNodes(report);
        // 注入 onNodeClick 回调
        r.nodes = r.nodes.map(function (n) {
          return Object.assign({}, n, {
            data: Object.assign({}, n.data, { onNodeClick: onSelectNode }),
          });
        });
        return r;
      },
      [report, onSelectNode]
    );

    var nodesState = RF.useNodesState(built.nodes);
    var edgesState = RF.useEdgesState(built.edges);

    // 当 report 变化时同步节点
    useEffect(
      function () {
        nodesState[1](built.nodes);
        edgesState[1](built.edges);
      },
      [built]
    );

    var onNodeClick = useCallback(
      function (_e, node) {
        if (onSelectNode) onSelectNode(node.data);
      },
      [onSelectNode]
    );

    if (!report) {
      return React.createElement(
        "div",
        { className: "empty-state" },
        React.createElement("div", { className: "icon" }, "◎"),
        React.createElement("div", { className: "text" }, "在左侧输入查询内容开始 OSINT 调查"),
        React.createElement(
          "div",
          { className: "text", style: { fontSize: "11px", opacity: 0.7 } },
          "调查结果将以节点图谱形式展示在此处"
        )
      );
    }

    return React.createElement(
      "div",
      { style: { width: "100%", height: "100%", position: "relative" } },
      loading
        ? React.createElement(
            "div",
            { className: "loading-overlay" },
            React.createElement("div", { className: "spinner-lg" }),
            React.createElement("div", { className: "loading-text" }, "正在执行 OSINT 调查，请稍候...")
          )
        : null,
      React.createElement(
        RF.ReactFlow,
        {
          nodes: nodesState[0],
          edges: edgesState[1],
          onNodesChange: nodesState[2],
          onEdgesChange: edgesState[2],
          onNodeClick: onNodeClick,
          nodeTypes: nodeTypes,
          fitView: true,
          fitViewOptions: { padding: 0.2 },
          minZoom: 0.2,
          maxZoom: 2.5,
          proOptions: { hideAttribution: false },
        },
        React.createElement(RF.Background, { color: "#e0e0e0", gap: 20, size: 1 }),
        React.createElement(RF.Controls, { showInteractive: false }),
        React.createElement(RF.MiniMap, {
          pannable: true,
          zoomable: true,
          nodeColor: function (n) {
            var map = {
              person: "#4a90d9",
              email: "#28a745",
              username: "#9c27b0",
              leak: "#dc3545",
              face: "#ff9800",
              domain: "#00bcd4",
              clearweb: "#607d8b",
            };
            return map[(n.data || {}).nodeType] || "#adb5bd";
          },
        })
      )
    );
  }

  // ============================================
  // 调查详情组件
  // ============================================
  function InvestigationDetail(props) {
    var report = props.report;
    var selectedNode = props.selectedNode;

    if (!report) {
      return React.createElement(
        "div",
        { className: "empty-state" },
        React.createElement("div", { className: "icon" }, "📋"),
        React.createElement("div", { className: "text" }, "暂无调查详情")
      );
    }

    return React.createElement(
      "div",
      null,
      React.createElement("div", { className: "section-title" }, "调查概览"),
      React.createElement(
        "div",
        { className: "meta-grid", style: { marginBottom: "12px" } },
        React.createElement(
          "div",
          { className: "meta-card" },
          React.createElement("div", { className: "label" }, "状态"),
          React.createElement(
            "span",
            { className: "badge " + statusBadgeClass(report.status) },
            report.status
          )
        ),
        React.createElement(
          "div",
          { className: "meta-card" },
          React.createElement("div", { className: "label" }, "耗时"),
          React.createElement("div", { className: "value" }, fmtDuration(report.duration_ms))
        ),
        React.createElement(
          "div",
          { className: "meta-card" },
          React.createElement("div", { className: "label" }, "创建时间"),
          React.createElement("div", { className: "value", style: { fontSize: "11px" } }, fmtTime(report.created_at))
        ),
        React.createElement(
          "div",
          { className: "meta-card" },
          React.createElement("div", { className: "label" }, "案件 ID"),
          React.createElement("div", { className: "value", style: { fontSize: "11px" } }, report.case_id || "-")
        )
      ),

      selectedNode
        ? React.createElement(
            React.Fragment,
            null,
            React.createElement("div", { className: "section-title" }, "选中节点详情"),
            React.createElement(NodeDetail, { data: selectedNode }),
            React.createElement("div", { style: { height: "12px" } })
          )
        : null,

      React.createElement("div", { className: "section-title" }, "Markdown 报告"),
      React.createElement("div", {
        className: "markdown-report",
        dangerouslySetInnerHTML: {
          __html: renderMarkdown(report.final_report || report.reflection || "（暂无报告）"),
        },
      })
    );
  }

  // 节点详情子组件
  function NodeDetail(props) {
    var data = props.data || {};
    var detail = data.detail;

    if (data.kind === "brief") {
      var brief = detail || {};
      return React.createElement(
        "div",
        null,
        React.createElement(
          "div",
          { className: "finding-item", style: { marginBottom: "4px" } },
          "目标: " + (brief.name || "-")
        ),
        React.createElement(
          "div",
          { className: "finding-item", style: { marginBottom: "4px" } },
          "类型: " + (brief.target_type || "-")
        ),
        brief.aliases && brief.aliases.length
          ? React.createElement(
              "div",
              { className: "finding-item", style: { marginBottom: "4px" } },
              "别名: " + brief.aliases.join(", ")
            )
          : null,
        brief.coverage_dimensions && brief.coverage_dimensions.length
          ? React.createElement(
              "div",
              { className: "finding-item" },
              "维度: " + brief.coverage_dimensions.join(", ")
            )
          : null
      );
    }

    if (data.kind === "agent") {
      var res = detail || {};
      return React.createElement(
        "div",
        null,
        React.createElement(
          "div",
          { className: "finding-item", style: { marginBottom: "4px" } },
          "Agent: " + (data.agentName || "-")
        ),
        React.createElement(
          "div",
          { className: "finding-item", style: { marginBottom: "4px" } },
          "状态: " + (res.status || "-") + "  耗时: " + fmtDuration(res.duration_ms)
        ),
        res.summary
          ? React.createElement(
              "div",
              { className: "finding-item", style: { marginBottom: "4px" } },
              "摘要: " + (typeof res.summary === "string" ? res.summary.slice(0, 200) : JSON.stringify(res.summary).slice(0, 200))
            )
          : null,
        res.errors && res.errors.length
          ? React.createElement(
              "div",
              { className: "error-msg", style: { marginTop: "4px" } },
              res.errors.join("; ")
            )
          : null,
        res.raw_findings && res.raw_findings.length
          ? React.createElement(
              "div",
              { style: { marginTop: "8px" } },
              React.createElement("div", { className: "section-title" }, "原始发现 (" + res.raw_findings.length + ")"),
              React.createElement(
                "div",
                { className: "findings-list" },
                res.raw_findings.slice(0, 20).map(function (f, i) {
                  return React.createElement(
                    "div",
                    { key: i, className: "finding-item" },
                    typeof f === "string" ? f : JSON.stringify(f)
                  );
                })
              )
            )
          : null
      );
    }

    // finding 节点
    var fStr = typeof detail === "string" ? detail : JSON.stringify(detail, null, 2);
    return React.createElement(
      "div",
      null,
      React.createElement(
        "div",
        { className: "finding-item", style: { marginBottom: "4px" } },
        "来源: " + (data.agentName || "-")
      ),
      React.createElement("pre", { className: "finding-item", style: { whiteSpace: "pre-wrap" } }, fStr)
    );
  }

  // ============================================
  // 调查列表组件
  // ============================================
  function InvestigationList(props) {
    var list = props.list || [];
    var currentId = props.currentId;
    var onLoad = props.onLoad;

    if (!list.length) {
      return React.createElement(
        "div",
        { style: { fontSize: "12px", color: "var(--color-text-secondary)", padding: "8px 0" } },
        "暂无历史调查"
      );
    }

    return React.createElement(
      "div",
      { className: "inv-list" },
      list.map(function (inv) {
        return React.createElement(
          "div",
          {
            key: inv.id,
            className: "inv-item" + (inv.id === currentId ? " active" : ""),
            onClick: function () {
              onLoad(inv);
            },
          },
          React.createElement("div", { className: "query" }, inv.query),
          React.createElement(
            "div",
            { className: "meta" },
            React.createElement(
              "span",
              null,
              React.createElement("span", {
                className: "status-dot " + (inv.status === "completed" ? "ok" : inv.status === "failed" ? "err" : "warn"),
              }),
              " " + inv.status
            ),
            React.createElement("span", null, fmtTime(inv.created_at))
          )
        );
      })
    );
  }

  // ============================================
  // 审计日志组件
  // ============================================
  function AuditLogs(props) {
    var logs = props.logs || [];
    if (!logs.length) {
      return React.createElement(
        "div",
        { style: { fontSize: "12px", color: "var(--color-text-secondary)", padding: "8px 0" } },
        "暂无审计日志"
      );
    }
    return React.createElement(
      "div",
      { style: { overflowX: "auto" } },
      React.createElement(
        "table",
        { className: "data-table" },
        React.createElement(
          "thead",
          null,
          React.createElement(
            "tr",
            null,
            React.createElement("th", null, "时间"),
            React.createElement("th", null, "目标"),
            React.createElement("th", null, "工具"),
            React.createElement("th", null, "置信度")
          )
        ),
        React.createElement(
          "tbody",
          null,
          logs.map(function (log, i) {
            return React.createElement(
              "tr",
              { key: i },
              React.createElement("td", null, fmtTime(log.created_at)),
              React.createElement("td", { title: log.target_val }, String(log.target_val || "").slice(0, 20)),
              React.createElement(
                "td",
                { style: { fontSize: "10px" } },
                (log.tools_used || []).join(", ").slice(0, 24)
              ),
              React.createElement("td", null, log.confidence != null ? Number(log.confidence).toFixed(2) : "-")
            );
          })
        )
      )
    );
  }

  // ============================================
  // 主应用组件
  // ============================================
  function App() {
    // 表单状态
    var query = useState("");
    var setQuery = query[1];
    query = query[0];
    var targetType = useState("person");
    var setTargetType = targetType[1];
    targetType = targetType[0];
    var authorized = useState(true);
    var setAuthorized = authorized[1];
    authorized = authorized[0];

    // 调查状态
    var report = useState(null);
    var setReport = report[1];
    report = report[0];
    var loading = useState(false);
    var setLoading = loading[1];
    loading = loading[0];
    var error = useState("");
    var setError = error[1];
    error = error[0];
    var selectedNode = useState(null);
    var setSelectedNode = selectedNode[1];
    selectedNode = selectedNode[0];

    // 列表状态
    var investigations = useState([]);
    var setInvestigations = investigations[1];
    investigations = investigations[0];
    var auditLogs = useState([]);
    var setAuditLogs = auditLogs[1];
    auditLogs = auditLogs[0];
    var tools = useState([]);
    var setTools = tools[1];
    tools = tools[0];
    var sysInfo = useState({});
    var setSysInfo = sysInfo[1];
    sysInfo = sysInfo[0];
    var health = useState({});
    var setHealth = health[1];
    health = health[0];

    // 详情面板 tab
    var detailTab = useState("detail");
    var setDetailTab = detailTab[1];
    detailTab = detailTab[0];

    // 初始加载：工具 / 信息 / 健康 / 历史
    var loadInitial = useCallback(function () {
      apiFetch("/api/sentinel/tools").then(function (data) {
        setTools(data.tools || []);
      }, function (e) { /* 忽略 */ });
      apiFetch("/api/sentinel/info").then(function (data) {
        setSysInfo(data);
      }, function (e) { /* 忽略 */ });
      apiFetch("/api/sentinel/health").then(function (data) {
        setHealth(data);
      }, function (e) { /* 忽略 */ });
      apiFetch("/api/sentinel/investigations?limit=20").then(function (data) {
        setInvestigations(data.investigations || []);
      }, function (e) { /* 忽略 */ });
      apiFetch("/api/sentinel/audit/default?limit=50").then(function (data) {
        setAuditLogs(data.logs || []);
      }, function (e) { /* 忽略 */ });
    }, []);

    useEffect(function () {
      loadInitial();
      // 每 60s 刷新健康与工具状态
      var timer = setInterval(function () {
        apiFetch("/api/sentinel/health").then(function (d) { setHealth(d); }, function () {});
        apiFetch("/api/sentinel/tools").then(function (d) { setTools(d.tools || []); }, function () {});
      }, 60000);
      return function () { clearInterval(timer); };
    }, [loadInitial]);

    // 开始调查
    var handleInvestigate = useCallback(function () {
      if (!query.trim()) return;
      setLoading(true);
      setError("");
      setSelectedNode(null);
      apiFetch("/api/sentinel/investigate", {
        method: "POST",
        body: JSON.stringify({
          query: query.trim(),
          target_type: targetType,
          authorized: authorized,
        }),
      }).then(
        function (data) {
          setReport(data);
          setLoading(false);
          setDetailTab("detail");
          // 刷新历史列表与审计
          apiFetch("/api/sentinel/investigations?limit=20").then(function (d) {
            setInvestigations(d.investigations || []);
          }, function () {});
          apiFetch("/api/sentinel/audit/default?limit=50").then(function (d) {
            setAuditLogs(d.logs || []);
          }, function () {});
        },
        function (e) {
          setError(e.message || "调查失败");
          setLoading(false);
        }
      );
    }, [query, targetType, authorized]);

    // 加载历史调查
    var handleLoadInvestigation = useCallback(function (inv) {
      setError("");
      setSelectedNode(null);
      apiFetch("/api/sentinel/investigation/" + inv.id).then(
        function (data) {
          setReport(data);
          setDetailTab("detail");
        },
        function (e) {
          setError(e.message || "加载失败");
        }
      );
    }, []);

    var handleSelectNode = useCallback(function (nodeData) {
      setSelectedNode(nodeData);
      setDetailTab("detail");
    }, []);

    return React.createElement(
      "div",
      { className: "app" },
      // 左侧工具栏
      React.createElement(
        "div",
        { className: "toolbar" },
        React.createElement(
          "div",
          { className: "app-header" },
          React.createElement("div", { className: "logo" }, "S"),
          React.createElement(
            "div",
            null,
            React.createElement("div", { className: "title" }, "SENTINEL"),
            React.createElement("div", { className: "subtitle" }, "OSINT 情报检索")
          )
        ),
        React.createElement(
          "div",
          null,
          React.createElement("div", { className: "section-title" }, "新建调查"),
          React.createElement(InvestigationForm, {
            query: query,
            setQuery: setQuery,
            targetType: targetType,
            setTargetType: setTargetType,
            authorized: authorized,
            setAuthorized: setAuthorized,
            onSubmit: handleInvestigate,
            loading: loading,
          }),
          error
            ? React.createElement("div", { className: "error-msg", style: { marginTop: "8px" } }, error)
            : null
        ),
        React.createElement(
          "div",
          null,
          React.createElement("div", { className: "section-title" }, "工具状态"),
          React.createElement(ToolList, { tools: tools })
        ),
        React.createElement(
          "div",
          null,
          React.createElement("div", { className: "section-title" }, "系统信息"),
          React.createElement(SystemInfo, { info: sysInfo, health: health })
        )
      ),
      // 中间画布
      React.createElement(
        "div",
        { className: "canvas-container" },
        React.createElement(FlowCanvas, {
          report: report,
          onSelectNode: handleSelectNode,
          loading: loading,
        })
      ),
      // 右侧详情面板
      React.createElement(
        "div",
        { className: "detail-panel" },
        React.createElement(
          "div",
          { className: "tab-bar" },
          React.createElement(
            "button",
            {
              className: "tab" + (detailTab === "detail" ? " active" : ""),
              onClick: function () { setDetailTab("detail"); },
            },
            "调查详情"
          ),
          React.createElement(
            "button",
            {
              className: "tab" + (detailTab === "history" ? " active" : ""),
              onClick: function () { setDetailTab("history"); },
            },
            "历史调查"
          ),
          React.createElement(
            "button",
            {
              className: "tab" + (detailTab === "audit" ? " active" : ""),
              onClick: function () { setDetailTab("audit"); },
            },
            "审计日志"
          )
        ),
        detailTab === "detail"
          ? React.createElement(InvestigationDetail, { report: report, selectedNode: selectedNode })
          : null,
        detailTab === "history"
          ? React.createElement(InvestigationList, {
              list: investigations,
              currentId: report ? report.id : null,
              onLoad: handleLoadInvestigation,
            })
          : null,
        detailTab === "audit"
          ? React.createElement(AuditLogs, { logs: auditLogs })
          : null
      )
    );
  }

  // ============================================
  // 渲染
  // ============================================
  var rootEl = document.getElementById("root");
  ReactDOM.createRoot(rootEl).render(React.createElement(App));
})();
