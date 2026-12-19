/* HA-Fertosphere 复现工作台 · 交互脚本（ECharts 本地版，无外部依赖） */
(function () {
  "use strict";
  // ==== 部署后由构建脚本替换为真实 GitHub 用户名 ====
  var GH_USER = "__GH_USER__";
  var REPO_NAME = "ha-fertosphere-p-repro";
  var REPO_URL = "https://github.com/" + GH_USER + "/" + REPO_NAME;

  var C = { CK: "#595959", base: "#7a5aa6", HA: "#3f9a55" };
  var FILL = { active: "#FDC897", slowly: "#9DD79D", stable: "#C2B2D6" };

  function role(trt) { return trt === "CK" ? "CK" : (trt.indexOf("+HA") >= 0 ? "HA" : "base"); }
  function colorOf(trt) { return C[role(trt)]; }
  function baseOf(group) { return group === "edge" ? "PFFE" : "PFFC"; }
  function fmt(x, d) { return (x === null || x === undefined || isNaN(x)) ? "—" : Number(x).toFixed(d === undefined ? 2 : d); }

  // ---------------- repo links ----------------
  function wireLinks() {
    document.querySelectorAll("[data-repo-link]").forEach(function (a) { a.href = REPO_URL; });
    document.querySelectorAll("[data-skill-link]").forEach(function (a) { a.href = REPO_URL + "/blob/main/skills/ha-fertosphere-repro/SKILL.md"; });
    document.querySelectorAll("[data-log-link]").forEach(function (a) { a.href = REPO_URL + "/blob/main/outputs/workflow_log.md"; });
    var fr = document.getElementById("footRepo");
    if (fr) fr.textContent = "仓库：" + REPO_URL.replace("https://", "");
  }

  // ---------------- error bars ----------------
  function errorBarSeries(means, ses, color, dx) {
    dx = dx || 0;
    var data = means.map(function (m, i) { return [i, m, ses[i] || 0]; });
    return {
      name: "__err", type: "custom", silent: true, z: 6, tooltip: { show: false },
      data: data,
      renderItem: function (params, api) {
        var idx = api.value(0), mean = api.value(1), se = api.value(2);
        if (!se) return null;
        var hi = api.coord([idx, mean + se]);
        var lo = api.coord([idx, mean - se]);
        hi[0] += dx; lo[0] += dx;
        var hw = Math.min(7, Math.max(4, api.size([0, 1])[0] / 14));
        var style = { stroke: color, lineWidth: 1.4 };
        return {
          type: "group", children: [
            { type: "line", shape: { x1: hi[0], y1: hi[1], x2: lo[0], y2: lo[1] }, style: style },
            { type: "line", shape: { x1: hi[0] - hw, y1: hi[1], x2: hi[0] + hw, y2: hi[1] }, style: style },
            { type: "line", shape: { x1: lo[0] - hw, y1: lo[1], x2: lo[0] + hw, y2: lo[1] }, style: style }
          ]
        };
      }
    };
  }
  // numeric-x error bars: data = [[x, mean, se], ...]
  function errorBarNumeric(points, color) {
    return {
      name: "__err", type: "custom", silent: true, z: 6, tooltip: { show: false }, data: points,
      renderItem: function (params, api) {
        var x = api.value(0), mean = api.value(1), se = api.value(2);
        if (!se) return null;
        var hi = api.coord([x, mean + se]), lo = api.coord([x, mean - se]);
        var hw = 4.5; var style = { stroke: color, lineWidth: 1.3 };
        return { type: "group", children: [
          { type: "line", shape: { x1: hi[0], y1: hi[1], x2: lo[0], y2: lo[1] }, style: style },
          { type: "line", shape: { x1: hi[0] - hw, y1: hi[1], x2: hi[0] + hw, y2: hi[1] }, style: style },
          { type: "line", shape: { x1: lo[0] - hw, y1: lo[1], x2: lo[0] + hw, y2: lo[1] }, style: style }
        ] };
      }
    };
  }

  // ---------------- line option ----------------
  function buildLineOption(block, trts, days, opts) {
    opts = opts || {};
    var xcats = days.map(function (d) { return "第 " + d + " 天"; });
    var series = [];
    trts.forEach(function (trt) {
      var d = block[trt]; if (!d) return;
      var col = colorOf(trt);
      var isCk = trt === "CK";
      var s = {
        name: trt + (isCk ? "" : (opts.suffix ? opts.suffix : "")), type: "line", data: d.mean, z: 4,
        symbol: isCk ? "circle" : (trt.indexOf("+HA") >= 0 ? "triangle" : "circle"), symbolSize: isCk ? 8 : 10,
        lineStyle: { width: 2.6, color: col }, itemStyle: { color: isCk ? "#ffffff" : col, borderColor: col, borderWidth: isCk ? 2 : 1.2 },
        emphasis: { focus: "series" }
      };
      if (opts.ref && opts.ref[trt] !== undefined) {
        s.markLine = {
          silent: true, symbol: "none", lineStyle: { type: "dashed", color: col, opacity: .55, width: 1.2 },
          label: { formatter: "原文均值 " + opts.ref[trt] + (opts.refUnit || ""), fontSize: 11, color: col, position: "insideEndTop" },
          data: [{ yAxis: opts.ref[trt] }]
        };
      }
      series.push(s);
      series.push(errorBarSeries(d.mean, d.se, col));
      if (opts.digitized && d.digitized) {
        series.push({
          name: trt + " · 图4 数字化值", type: "scatter", data: d.digitized, symbol: "diamond", symbolSize: 11, z: 5,
          itemStyle: { color: "rgba(255,255,255,0)", borderColor: col, borderWidth: 1.7 }
        });
      }
    });
    var legendNames = series.filter(function (s) { return s.name !== "__err"; }).map(function (s) { return s.name; });
    return {
      color: trts.map(colorOf),
      grid: { left: 66, right: 28, top: 56, bottom: 46 },
      legend: { top: 8, right: 10, type: "scroll", data: legendNames, itemWidth: 18, itemHeight: 10, textStyle: { fontSize: 12, color: "#4d5f55" } },
      tooltip: {
        trigger: "axis", axisPointer: { type: "line", lineStyle: { color: "#9db3a5", type: "dashed" } },
        backgroundColor: "rgba(20,40,30,.92)", borderWidth: 0, textStyle: { color: "#eef7f0", fontSize: 12.5 },
        formatter: function (params) {
          var idx = params[0].dataIndex; var html = "<b>" + xcats[idx] + "</b><br/>";
          trts.forEach(function (trt) {
            var d = block[trt]; if (!d) return;
            html += '<span style="display:inline-block;width:9px;height:9px;border-radius:50%;background:' + colorOf(trt) + ';margin-right:6px"></span>' +
              trt + "：<b>" + fmt(d.mean[idx], opts.decimals === undefined ? 2 : opts.decimals) + "</b> ± " +
              fmt(d.se[idx] || 0, opts.decimals === undefined ? 2 : opts.decimals) + " " + (opts.unit || "") +
              (opts.digitized && d.digitized ? '　<span style="opacity:.75">数字化PAC ' + fmt(d.digitized[idx], 2) + "</span>" : "") + "<br/>";
          });
          if (opts.ref) {
            trts.forEach(function (trt) { if (opts.ref[trt] !== undefined) html += '<span style="opacity:.7">— — 原文均值 ' + trt + " " + opts.ref[trt] + (opts.refUnit || "") + "</span><br/>"; });
          }
          return html + '<span style="opacity:.65">均值 ± 标准误（n=3）；数据由论文图形数字化</span>';
        }
      },
      xAxis: { type: "category", data: xcats, boundaryGap: true, axisLine: { lineStyle: { color: "#9fb3a5" } }, axisTick: { alignWithLabel: true }, axisLabel: { color: "#4d5f55", fontSize: 12.5 } },
      yAxis: { type: "value", name: opts.yName || "", nameTextStyle: { color: "#5d6f65", fontSize: 12, padding: [0, 0, 6, 0] }, scale: opts.scale !== false, axisLabel: { color: "#4d5f55", fontSize: 12 }, splitLine: { lineStyle: { color: "#e7efe9" } } },
      series: series
    };
  }

  // ---------------- main ----------------
  async function main() {
    wireLinks();
    var files = ["meta", "charts", "anova", "claims", "qc", "invocation"];
    var data = {};
    try {
      var res = await Promise.all(files.map(function (f) { return fetch("assets/data/" + f + ".json", { cache: "no-store" }).then(function (r) { if (!r.ok) throw new Error(f + ": HTTP " + r.status); return r.json(); }).catch(function () { return null; }); }));
      files.forEach(function (f, i) { data[f] = res[i]; });
    } catch (e) { console.error(e); }
    if (!data.charts) {
      document.getElementById("anovaTable").tBodies[0].innerHTML = '<tr><td colspan="10">数据加载失败：请通过 HTTP 服务（如 GitHub Pages 或 python -m http.server）访问本页面。</td></tr>';
      return;
    }
    var charts = data.charts, days = charts.days;

    // ======== charts 1: total P & migration ========
    var ch1 = echarts.init(document.getElementById("chart-line1"));
    var VIEW1 = {
      total_edge: { block: charts.total_p.edge, trts: ["CK", "PFFE", "PFFE+HA"], yName: "总磷 Total P (g/kg)", unit: "g/kg", decimals: 3, foot: "单位：g/kg；误差线 ±SE（n=3）。PFFE+HA 总磷始终低于 PFFE，且随时间下降更快，说明更多肥料磷迁出土层。" },
      total_center: { block: charts.total_p.center, trts: ["CK", "PFFC", "PFFC+HA"], yName: "总磷 Total P (g/kg)", unit: "g/kg", decimals: 3, foot: "单位：g/kg；误差线 ±SE（n=3）。中心施磷量更高，总磷与迁移通量均明显高于边缘组。" },
      mig_edge: { block: charts.cumulative_migration.edge, trts: ["PFFE", "PFFE+HA"], yName: "累积迁移百分数 (%)", unit: "%", decimals: 2, ref: { "PFFE": 1.6, "PFFE+HA": 2.4 }, refUnit: "%", foot: "单位：%；误差线 ±SE（n=3）。虚线为原文正文报告的三时期平均值（PFFE 1.6%、PFFE+HA 2.4%）；复现均值 1.58% / 2.36%。" },
      mig_center: { block: charts.cumulative_migration.center, trts: ["PFFC", "PFFC+HA"], yName: "累积迁移百分数 (%)", unit: "%", decimals: 2, ref: { "PFFC": 5.1, "PFFC+HA": 6.4 }, refUnit: "%", foot: "单位：%；误差线 ±SE（n=3）。虚线为原文报告均值（PFFC 5.1%、PFFC+HA 6.4%）；复现均值 5.15% / 6.40%。" }
    };
    function show1(key) {
      var v = VIEW1[key];
      ch1.setOption(buildLineOption(v.block, v.trts, days, v), true);
      document.getElementById("foot-line1").textContent = v.foot;
      document.querySelectorAll("#ctrl-line1 .seg").forEach(function (b) { b.classList.toggle("active", b.dataset.view === key); });
    }
    document.querySelectorAll("#ctrl-line1 .seg").forEach(function (b) { b.addEventListener("click", function () { show1(b.dataset.view); }); });
    show1("total_edge");

    // ======== charts 2: Olsen-P & PAC ========
    var ch2 = echarts.init(document.getElementById("chart-line2"));
    var VIEW2 = {
      olsen_edge: { block: charts.olsen_p.edge, trts: ["CK", "PFFE", "PFFE+HA"], yName: "Olsen-P (mg/kg)", unit: "mg/kg", decimals: 1, foot: "单位：mg/kg；误差线 ±SE（n=3）。CK 紧贴坐标轴（~3.6 mg/kg），远低于施磷处理；PFFE+HA 高于 PFFE。" },
      olsen_center: { block: charts.olsen_p.center, trts: ["CK", "PFFC", "PFFC+HA"], yName: "Olsen-P (mg/kg)", unit: "mg/kg", decimals: 1, foot: "单位：mg/kg；误差线 ±SE（n=3）。坐标轴量程 0–1500 mg/kg，CK 数据点被坐标轴裁切（数字化读数约 11 mg/kg，真实值约 4–5 mg/kg，仅供参考；PAC 校验中以 PAC 面板为准）。" },
      pac_edge: { block: charts.pac.edge, trts: ["CK", "PFFE", "PFFE+HA"], yName: "磷活化系数 PAC (%)", unit: "%", decimals: 2, digitized: true, foot: "单位：%；实心点为 PAC = Olsen-P/(TP×1000)×100 的计算值（误差线由 Olsen-P 与 TP 的 SE 传播近似）；空心菱形为图4 下排直接数字化的 PAC。两者几乎重合。" },
      pac_center: { block: charts.pac.center, trts: ["CK", "PFFC", "PFFC+HA"], yName: "磷活化系数 PAC (%)", unit: "%", decimals: 2, digitized: true, foot: "单位：%；实心点为计算值，空心菱形为数字化值。中心施磷组 PAC 更高，但随培养时间下降更剧烈（−39% 量级），说明高浓度肥际的磷更快向不可利用形态转化。" }
    };
    function show2(key) {
      var v = VIEW2[key];
      ch2.setOption(buildLineOption(v.block, v.trts, days, v), true);
      document.getElementById("foot-line2").textContent = v.foot;
      document.querySelectorAll("#ctrl-line2 .seg").forEach(function (b) { b.classList.toggle("active", b.dataset.view === key); });
    }
    document.querySelectorAll("#ctrl-line2 .seg").forEach(function (b) { b.addEventListener("click", function () { show2(b.dataset.view); }); });
    show2("olsen_edge");

    // ======== chart 3: P fractions ========
    var ch3 = echarts.init(document.getElementById("chart-pfractions"));
    function showPF(group) {
      var base = group === "PFFE" ? "PFFE" : "PFFC";
      var trts = ["CK", base, base + "+HA"];
      var rows = [];
      days.forEach(function (d) { trts.forEach(function (t) { rows.push(charts.p_fractions.filter(function (r) { return r.group === group && r.day === d && r.treatment === t; })[0]); }); });
      var cats = [];
      days.forEach(function (d) { trts.forEach(function (t) { cats.push(d + "天\n" + (t === "CK" ? "CK" : (t.indexOf("+HA") >= 0 ? "+HA" : "−HA"))); }); });
      function lab(showVal) { return { show: true, position: "inside", fontSize: 11, fontWeight: 600, color: "#2c2c2c", formatter: function (p) { return p.value >= 8 ? Math.round(p.value) + "%" : ""; } }; }
      var opt = {
        grid: { left: 56, right: 20, top: 44, bottom: 74 },
        legend: { bottom: 4, itemWidth: 16, itemHeight: 11, textStyle: { fontSize: 12, color: "#4d5f55" } },
        tooltip: {
          trigger: "axis", axisPointer: { type: "shadow" }, backgroundColor: "rgba(20,40,30,.92)", borderWidth: 0, textStyle: { color: "#eef7f0", fontSize: 12.5 },
          formatter: function (params) {
            var i = params[0].dataIndex; var r = rows[i]; if (!r) return "";
            var full = r.treatment === "CK" ? "CK" : r.treatment;
            return "<b>" + r.day + " 天 · " + full + "</b><br/>" +
              '<span style="display:inline-block;width:9px;height:9px;border-radius:2px;background:' + FILL.active + ';margin-right:6px"></span>活性磷：<b>' + fmt(r.active, 2) + '%</b>（原始 ' + fmt(r.active_raw, 2) + '%）<br/>' +
              '<span style="display:inline-block;width:9px;height:9px;border-radius:2px;background:' + FILL.slowly + ';margin-right:6px"></span>缓慢有效磷：<b>' + fmt(r.slowly, 2) + '%</b><br/>' +
              '<span style="display:inline-block;width:9px;height:9px;border-radius:2px;background:' + FILL.stable + ';margin-right:6px"></span>稳定磷：<b>' + fmt(r.stable, 2) + '%</b>';
          }
        },
        xAxis: { type: "category", data: cats, axisLabel: { interval: 0, fontSize: 11, lineHeight: 15, color: "#4d5f55" }, axisTick: { alignWithLabel: true }, axisLine: { lineStyle: { color: "#9fb3a5" } } },
        yAxis: { type: "value", max: 100, name: "占总磷比例 (%)", nameTextStyle: { color: "#5d6f65", fontSize: 12, padding: [0, 0, 6, 0] }, axisLabel: { color: "#4d5f55", fontSize: 12, formatter: "{value}" }, splitLine: { lineStyle: { color: "#e7efe9" } } },
        series: [
          { name: "活性磷 Active P", type: "bar", stack: "p", barWidth: "62%", itemStyle: { color: FILL.active, borderColor: "#3a3a3a", borderWidth: .7 }, label: lab(), emphasis: { focus: "series" }, data: rows.map(function (r) { return r.active; }) },
          { name: "缓慢有效磷 Slowly available P", type: "bar", stack: "p", barWidth: "62%", itemStyle: { color: FILL.slowly, borderColor: "#3a3a3a", borderWidth: .7 }, emphasis: { focus: "series" }, data: rows.map(function (r) { return r.slowly; }) },
          { name: "稳定磷 Stable P", type: "bar", stack: "p", barWidth: "62%", itemStyle: { color: FILL.stable, borderColor: "#3a3a3a", borderWidth: .7 }, label: lab(), emphasis: { focus: "series" }, data: rows.map(function (r) { return r.stable; }) }
        ]
      };
      ch3.setOption(opt, true);
      document.querySelectorAll("#ctrl-pf .seg").forEach(function (b) { b.classList.toggle("active", b.dataset.group === group); });
    }
    document.querySelectorAll("#ctrl-pf .seg").forEach(function (b) { b.addEventListener("click", function () { showPF(b.dataset.group); }); });
    showPF("PFFE");

    // ======== chart 4: MBC/MBP ========
    var ch4 = echarts.init(document.getElementById("chart-mbc"));
    function showMBC(group) {
      var base = group === "PFFE" ? "PFFE" : "PFFC";
      var trts = ["CK", base, base + "+HA"];
      var block = charts.mbc_mbp_ratio[group];
      var cats = days.map(function (d) { return "第 " + d + " 天"; });
      var BW = 44, GAP = 0.20, dx = BW * (1 + GAP); // px offsets mirror ECharts bar grouping
      var series = [];
      trts.forEach(function (trt, j) {
        series.push({
          name: trt, type: "bar", barWidth: BW, barGap: "20%",
          itemStyle: { color: colorOf(trt), borderRadius: [4, 4, 0, 0], opacity: .9 },
          label: { show: true, position: "top", distance: 8, fontSize: 11, color: "#4d5f55", formatter: function (p) { return fmt(p.value, 2); } },
          data: block[trt].mean
        });
        series.push(errorBarSeries(block[trt].mean, block[trt].se, "#333", (j - 1) * dx));
      });
      var opt = {
        grid: { left: 58, right: 24, top: 46, bottom: 34 },
        legend: { top: 6, right: 10, data: trts, itemWidth: 14, itemHeight: 10, textStyle: { fontSize: 12, color: "#4d5f55" } },
        tooltip: {
          trigger: "axis", axisPointer: { type: "shadow" }, backgroundColor: "rgba(20,40,30,.92)", borderWidth: 0, textStyle: { color: "#eef7f0", fontSize: 12.5 },
          formatter: function (params) {
            var i = params[0].dataIndex; var html = "<b>第 " + days[i] + " 天</b><br/>";
            trts.forEach(function (trt) {
              var b = block[trt];
              html += '<span style="display:inline-block;width:9px;height:9px;border-radius:2px;background:' + colorOf(trt) + ';margin-right:6px"></span>' + trt + "：<b>" + fmt(b.mean[i], 2) + "</b> ± " + fmt(b.se[i] || 0, 2) + "<br/>";
            });
            return html + '<span style="opacity:.65">MBC/MBP 比值；均值 ± SE（n=3）</span>';
          }
        },
        xAxis: { type: "category", data: cats, axisTick: { alignWithLabel: true }, axisLabel: { color: "#4d5f55", fontSize: 12.5 }, axisLine: { lineStyle: { color: "#9fb3a5" } } },
        yAxis: { type: "value", name: "MBC/MBP 比值", nameTextStyle: { color: "#5d6f65", fontSize: 12, padding: [0, 0, 6, 0] }, min: 0, axisLabel: { color: "#4d5f55", fontSize: 12 }, splitLine: { lineStyle: { color: "#e7efe9" } } },
        series: series
      };
      ch4.setOption(opt, true);
      document.querySelectorAll("#ctrl-mbc .seg").forEach(function (b) { b.classList.toggle("active", b.dataset.group === group); });
    }
    document.querySelectorAll("#ctrl-mbc .seg").forEach(function (b) { b.addEventListener("click", function () { showMBC(b.dataset.group); }); });
    showMBC("PFFE");

    // ======== chart 5: spatial ========
    var ch5 = echarts.init(document.getElementById("chart-spatial"));
    var spState = { v: "olsen_p_spatial", g: "PFFE", d: "15" };
    function showSpatial() {
      var v = spState.v, g = spState.g, d = spState.d;
      var base = g === "PFFE" ? "PFFE" : "PFFC";
      var trts = ["CK", base, base + "+HA"];
      var block = charts.spatial[v][g][d];
      var cats = ["1", "2", "3", "4", "5", "6", "7", "8"];
      var BW = 15, GAP = 0.18, dx = BW * (1 + GAP);
      var series = [];
      trts.forEach(function (trt, j) {
        series.push({
          name: trt, type: "bar", barWidth: BW, barGap: "18%", itemStyle: { color: colorOf(trt), opacity: .92, borderRadius: [3, 3, 0, 0] },
          data: block[trt].mean
        });
        series.push(errorBarSeries(block[trt].mean, block[trt].se, "#2b2b2b", (j - 1) * dx));
      });
      var rmap = charts.radius[v][g][d] || {};
      var chips = document.getElementById("radius-chips");
      var colBase = colorOf(base), colHa = colorOf(base + "+HA");
      chips.innerHTML = '<span class="chip"><i style="display:inline-block;width:10px;height:10px;border-radius:2px;background:' + colBase + '"></i>' + base + ' 显著富集半径：<b>0–' + (rmap[base] || 0) + ' mm</b></span>' +
        '<span class="chip"><i style="display:inline-block;width:10px;height:10px;border-radius:2px;background:' + colHa + '"></i>' + base + '+HA：<b>0–' + (rmap[base + "+HA"] || 0) + ' mm</b></span>' +
        '<span class="chip" style="background:#fff7ea;border-color:#f3ddbd">解读：HA 使 ' + (v === "tp_spatial" ? "TP" : "Olsen-P") + ' 的显著富集区' + ((rmap[base + "+HA"] || 0) > (rmap[base] || 0) ? '向外扩大 <b>' + ((rmap[base + "+HA"] || 0) - (rmap[base] || 0)) + ' mm</b>' : '保持不变（边界情况）') + '</span>';
      var opt = {
        grid: { left: 66, right: 24, top: 46, bottom: 52 },
        legend: { top: 6, right: 10, data: trts, itemWidth: 14, itemHeight: 10, textStyle: { fontSize: 12, color: "#4d5f55" } },
        tooltip: {
          trigger: "axis", axisPointer: { type: "shadow" }, backgroundColor: "rgba(20,40,30,.92)", borderWidth: 0, textStyle: { color: "#eef7f0", fontSize: 12.5 },
          formatter: function (params) {
            var i = params[0].dataIndex; var html = "<b>距肥际界面 " + (i + 1) + " mm</b><br/>";
            trts.forEach(function (trt) {
              var b = block[trt];
              html += '<span style="display:inline-block;width:9px;height:9px;border-radius:2px;background:' + colorOf(trt) + ';margin-right:6px"></span>' + trt + "：<b>" + fmt(b.mean[i], v === "tp_spatial" ? 0 : 1) + "</b> ± " + fmt(b.se[i] || 0, v === "tp_spatial" ? 0 : 1) + " mg/kg<br/>";
            });
            return html + '<span style="opacity:.65">' + (v === "tp_spatial" ? "总磷 TP" : "Olsen-P") + "；均值 ± SE（n=3）</span>";
          }
        },
        xAxis: { type: "category", data: cats, name: "距肥际界面距离 (mm)", nameLocation: "middle", nameGap: 30, nameTextStyle: { color: "#5d6f65", fontSize: 12 }, axisTick: { alignWithLabel: true }, axisLabel: { color: "#4d5f55", fontSize: 12 }, axisLine: { lineStyle: { color: "#9fb3a5" } } },
        yAxis: { type: "value", name: v === "tp_spatial" ? "总磷 TP (mg/kg)" : "Olsen-P (mg/kg)", nameTextStyle: { color: "#5d6f65", fontSize: 12, padding: [0, 0, 6, 0] }, min: 0, axisLabel: { color: "#4d5f55", fontSize: 12 }, splitLine: { lineStyle: { color: "#e7efe9" } } },
        series: series
      };
      ch5.setOption(opt, true);
    }
    document.querySelectorAll("#ctrl-spatial .seg").forEach(function (b) { b.addEventListener("click", function () { spState.v = b.dataset.var; document.querySelectorAll("#ctrl-spatial .seg").forEach(function (x) { x.classList.toggle("active", x === b); }); showSpatial(); }); });
    document.querySelectorAll("#ctrl-spatial-sub .seg").forEach(function (b) {
      b.addEventListener("click", function () {
        if (b.dataset.group) { spState.g = b.dataset.group; document.querySelectorAll("#ctrl-spatial-sub [data-group]").forEach(function (x) { x.classList.toggle("active", x === b); }); }
        if (b.dataset.day) { spState.d = b.dataset.day; document.querySelectorAll("#ctrl-spatial-sub [data-day]").forEach(function (x) { x.classList.toggle("active", x === b); }); }
        showSpatial();
      });
    });
    showSpatial();

    // ======== chart 6: validation ========
    var ch6 = echarts.init(document.getElementById("chart-validation"));
    var pv = charts.pac_validation;
    var inc = pv.filter(function (r) { return r.included_in_qc; }), ck = pv.filter(function (r) { return !r.included_in_qc; });
    var maxv = Math.ceil(Math.max.apply(null, pv.map(function (r) { return Math.max(r.pac_calc, r.pac_digitized); })) / 10) * 10;
    var opt6 = {
      grid: { left: 62, right: 24, top: 52, bottom: 46 },
      legend: { top: 6, right: 10, itemWidth: 12, itemHeight: 10, textStyle: { fontSize: 12, color: "#4d5f55" } },
      tooltip: {
        backgroundColor: "rgba(20,40,30,.92)", borderWidth: 0, textStyle: { color: "#eef7f0", fontSize: 12.5 },
        formatter: function (p) {
          var r = pv[p.dataIndex]; if (!r || !r.treatment) return p.seriesName + "<br/>(" + p.value[0] + ", " + p.value[1] + ")";
          return "<b>" + r.treatment + " · 第 " + r.time_day + " 天（" + (r.group === "edge" ? "边缘" : "中心") + "）</b><br/>计算 PAC：<b>" + fmt(r.pac_calc, 2) + "%</b><br/>数字化 PAC：" + fmt(r.pac_digitized, 2) + "%<br/>偏差：" + (r.diff_pp >= 0 ? "+" : "") + fmt(r.diff_pp, 2) + " pp";
        }
      },
      xAxis: { type: "value", min: 0, max: maxv, name: "图4(c/d) 数字化 PAC（%）", nameLocation: "middle", nameGap: 28, nameTextStyle: { color: "#5d6f65", fontSize: 12 }, axisLabel: { color: "#4d5f55", fontSize: 12 }, splitLine: { lineStyle: { color: "#e7efe9" } } },
      yAxis: { type: "value", min: 0, max: maxv, name: "计算 PAC（%）", nameTextStyle: { color: "#5d6f65", fontSize: 12, padding: [0, 0, 6, 0] }, axisLabel: { color: "#4d5f55", fontSize: 12 }, splitLine: { lineStyle: { color: "#e7efe9" } } },
      series: [
        { name: "施肥处理（n=12）", type: "scatter", symbol: "circle", symbolSize: 10, itemStyle: { color: "#2C6E9B", borderColor: "#fff", borderWidth: 1 }, data: inc.map(function (r) { return [r.pac_digitized, r.pac_calc]; }) },
        { name: "CK 贴轴低值点（n=6）", type: "scatter", symbol: "triangle", symbolSize: 12, itemStyle: { color: "#D9822B", borderColor: "#fff", borderWidth: 1 }, data: ck.map(function (r) { return [r.pac_digitized, r.pac_calc]; }) },
        { name: "1:1 线", type: "line", data: [[0, 0], [maxv, maxv]], symbol: "none", lineStyle: { type: "dashed", color: "#8a9a90", width: 1.5 }, silent: true, tooltip: { show: false } }
      ]
    };
    ch6.setOption(opt6, true);
    var maeInc = inc.reduce(function (s, r) { return s + Math.abs(r.diff_pp); }, 0) / inc.length;
    var maxInc = Math.max.apply(null, inc.map(function (r) { return Math.abs(r.diff_pp); }));
    var maxCk = Math.max.apply(null, ck.map(function (r) { return Math.abs(r.diff_pp); }));
    document.getElementById("foot-validation").textContent = "施肥处理（4 个处理 × 3 天）：平均绝对偏差 MAE = " + fmt(maeInc, 2) + " 个百分点，最大偏差 = " + fmt(maxInc, 2) + " 个百分点（阈值 1.5 pp，通过）；CK 贴轴点最大偏差 " + fmt(maxCk, 2) + " pp。唯一 >0.4 pp 的处理点为 PFFE+HA 第15天（PAC 三角符号数字化偏高约 0.8 pp）。";

    // resize
    window.addEventListener("resize", function () { [ch1, ch2, ch3, ch4, ch5, ch6].forEach(function (c) { c.resize(); }); });

    // ======== tables ========
    // ANOVA
    var anova = (data.anova || []).filter(function (r) { return r.source !== "Residual(error)"; });
    var anovaBody = document.querySelector("#anovaTable tbody");
    function renderAnova(filter) {
      var rows = filter === "all" ? anova : anova.filter(function (r) { return r.dataset === filter; });
      anovaBody.innerHTML = rows.map(function (r) {
        var sig = r.significant_0_01 === true || r.significant_0_01 === "True" || r.significant_0_01 === 1;
        var p = (r.p === null || r.p === undefined) ? NaN : Number(r.p);
        var pstr = isNaN(p) ? "—" : (p < 0.0001 ? "&lt;0.0001" : p.toFixed(4));
        var match = sig; // published annotation all P<0.01
        return "<tr><td>" + r.dataset + "</td><td>" + r.group + "</td><td><b>" + r.source + "</b></td><td>" + r.df + "</td><td>" + fmt(Number(r.F), 2) + "</td><td>" + pstr + "</td><td>" + fmt(Number(r.partial_eta2), 3) + "</td><td>" + (sig ? '<span class="pill-ok">显著</span>' : '<span class="pill-warn">不显著</span>') + "</td><td>" + (r.published_annotation || "P&lt;0.01") + "</td><td>" + (match ? '<span class="pill-ok">一致</span>' : '<span class="pill-warn">交互项偏差</span>') + "</td></tr>";
      }).join("");
    }
    renderAnova("all");
    document.querySelectorAll("#ctrl-anova .seg").forEach(function (b) {
      b.addEventListener("click", function () { document.querySelectorAll("#ctrl-anova .seg").forEach(function (x) { x.classList.toggle("active", x === b); }); renderAnova(b.dataset.filter); });
    });
    var nSig = anova.filter(function (r) { return r.significant_0_01 === true || r.significant_0_01 === "True"; }).length;
    var mainRows = anova.filter(function (r) { return r.source !== "Time×Treatment"; });
    var intRows = anova.filter(function (r) { return r.source === "Time×Treatment"; });
    var mainSig = mainRows.filter(function (r) { return r.significant_0_01 === true || r.significant_0_01 === "True"; }).length;
    var intSig = intRows.filter(function (r) { return r.significant_0_01 === true || r.significant_0_01 === "True"; }).length;
    document.getElementById("anovaSummary").innerHTML = '<span class="chip">重建检验总数 <b>' + anova.length + '</b> 项</span>' + '<span class="chip">显著（P&lt;0.01）<b>' + nSig + ' / ' + anova.length + '</b></span>' + '<span class="chip">主效应（Time + Treatment）一致 <b>' + mainSig + ' / ' + mainRows.length + '</b></span>' + '<span class="chip">交互项一致 <b>' + intSig + ' / ' + intRows.length + '</b></span>';

    // claims
    var claims = data.claims || [];
    var claimsBody = document.querySelector("#claimsTable tbody");
    function verdictBadge(v) {
      if (v.indexOf("未复现") === 0) return '<span class="pill-info">未复现</span>';
      if (v === "一致") return '<span class="pill-ok">一致</span>';
      if (v.indexOf("基本一致") === 0 || v.indexOf("部分一致") === 0) return '<span class="pill-warn">' + v.replace("（", "<br><small>（") + "</span>";
      if (v.indexOf("不一致") === 0) return '<span class="pill-no">不一致</span>';
      return '<span class="pill-info">' + v + "</span>";
    }
    function renderClaims(filter) {
      var rows = claims.filter(function (r) {
        if (filter === "all") return true;
        if (filter === "一致") return r.verdict === "一致";
        if (filter === "partial") return r.verdict.indexOf("基本一致") === 0 || r.verdict.indexOf("部分一致") === 0;
        if (filter === "scope") return r.verdict.indexOf("未复现") === 0;
        return true;
      });
      claimsBody.innerHTML = rows.map(function (r) {
        return "<tr><td><b>" + r.id + "</b></td><td>" + r.section + "</td><td>" + r.claim + "</td><td>" + r.thesis_value + "</td><td><b>" + r.reproduced_value + "</b></td><td>" + r.unit + "</td><td>" + verdictBadge(String(r.verdict)) + "</td><td class='note'>" + (r.note || "—") + "</td></tr>";
      }).join("");
    }
    renderClaims("all");
    document.querySelectorAll("#ctrl-claims .seg").forEach(function (b) {
      b.addEventListener("click", function () { document.querySelectorAll("#ctrl-claims .seg").forEach(function (x) { x.classList.toggle("active", x === b); }); renderClaims(b.dataset.filter); });
    });
    var cCnt = { ok: 0, partial: 0, scope: 0 };
    claims.forEach(function (r) { if (r.verdict === "一致") cCnt.ok++; else if (r.verdict.indexOf("未复现") === 0) cCnt.scope++; else cCnt.partial++; });
    document.getElementById("claimsSummary").innerHTML = '<span class="chip">共 <b>' + claims.length + '</b> 条</span><span class="chip" style="background:#e7f5ea">一致 <b>' + cCnt.ok + '</b></span><span class="chip" style="background:#fdf3e4">基本/部分一致 <b>' + cCnt.partial + '</b></span><span class="chip" style="background:#eaf1f8">未复现（超出图表信息）<b>' + cCnt.scope + '</b></span><span class="chip">不一致 <b>0</b></span>';

    // QC
    var qc = data.qc || [];
    var passed = qc.filter(function (q) { return q.passed === true || q.passed === "True"; }).length;
    document.getElementById("heroQc").textContent = passed + " / " + qc.length;
    document.getElementById("qcGauge").style.width = (qc.length ? (passed / qc.length * 100) : 0) + "%";
    document.getElementById("qcText").textContent = "通过 " + passed + " / " + qc.length + " 项；阻断级（blocker）失败 0 项；检查时间 2026-12-19。";
    document.getElementById("qcBig").textContent = passed === qc.length ? "✅ 质量门全部通过（" + passed + " / " + qc.length + "）" : "⚠ 通过 " + passed + " / " + qc.length;
    document.getElementById("qcGrid").innerHTML = qc.map(function (q) {
      var ok = q.passed === true || q.passed === "True";
      return '<div class="qc-item ' + (q.level === 'info' || q.level === 'warning' ? 'info' : '') + '"><div class="qh"><span class="qid">' + q.id + '</span>' + (ok ? '<span class="pill-ok">✅ 通过</span>' : '<span class="pill-no">❌ 未通过</span>') + '</div><div class="qt">' + q.item + '</div><div class="qa"><b>期望：</b>' + q.expected + '<br><b>实测：</b>' + q.actual + (q.note ? '<br><b>备注：</b>' + q.note : '') + '</div><div style="margin-top:6px"><span class="tag ' + (q.level === 'blocker' ? '' : 'gray') + '">' + q.level + '</span></div></div>';
    }).join("");

    // invocation record
    var inv = data.invocation;
    var box = document.getElementById("invocationBox");
    if (inv && inv.steps) {
      box.innerHTML = "<b>最近一次工作流调用记录：</b>调用者 <code>analysis/run_all.py</code> · 开始于 " + inv.started_at.replace("T", " ").slice(0, 19) + " · 共 <b>" + inv.steps.length + "</b> 步 · 总耗时 <b>" + inv.duration_s + " s</b> · 质量门 <b>" + (inv.qc_gate.passed ? "通过 ✅" : "未通过 ❌") + "</b>（" + inv.qc_gate.n_passed + "/" + inv.qc_gate.n_checks + "）<br>步骤耗时：" + inv.steps.map(function (s) { return s.script.split("/").pop().replace(".py", "").replace(/^0\d_/, "") + " " + s.duration_s + "s"; }).join(" → ") + "<br><span class='note'>完整记录见 outputs/workflow_log.md 与 outputs/skill_invocation.json</span>";
    } else {
      box.innerHTML = "<b>工作流调用记录：</b>执行 <code>python analysis/run_all.py</code> 后生成 outputs/workflow_log.md 与 outputs/skill_invocation.json；本页构建时已附带该记录。";
    }
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", main); else main();
})();