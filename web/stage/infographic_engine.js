/**
 * CineLoom V6.5 高信息密度视觉叙事引擎（Infographic & Crowd Engine）:
 * 100% 融入现有 2.5D 暗夜电影舞台，纯 Canvas2D 确定性渲染（16:9 & 9:16 原生自适应，零重滤镜卡顿）：
 *  - overlays     : big_stat（滚动大字数据）/ callout（分栏强调 + 手绘下划线/红圈/划掉/弧形字）/ scroll_card（古卷轴或档案卡展开 + 红圈重点词）
 *  - stroke_paths : 虚线路线、因果箭头、等高线、笔尖流光与起终点打叉/打勾/标点
 *  - crowd_sim    : 10~150 人群体阵营模拟（scatter / grid / ring / split 平滑迁移、染色、举手、+N 转化脉冲圈）
 *  - compare      : 2~3 栏量化落差对比（bars / stacks / bowls 风格动态涨落）
 */
(function (global) {
  'use strict';

  const C = global.CineCore;

  const DEFAULT_PALETTE = {
    gold: '#F5C36A',
    amber: '#F0A442',
    red: '#EE5A52',
    crimson: '#E24743',
    slate: '#8EA0B8',
    gray: '#8EA0B8',
    cyan: '#59C9FF',
    mint: '#4EC99B',
    white: '#FAF6EE',
  };

  function isVertical() { return C.aspect === '9:16'; }

  function resolveColor(name, fallback) {
    if (!name) return fallback || '#F5C36A';
    const low = String(name).trim().toLowerCase();
    return DEFAULT_PALETTE[low] || String(name);
  }

  function mapX(x16) {
    if (!isVertical()) return x16;
    return C.lerp(68, C.W - 68, C.clamp(x16 / 1920, -0.05, 1.05));
  }

  function mapY(y16) {
    if (!isVertical()) return y16;
    return 250 + (y16 / 1080) * 1340;
  }

  function mapW(w16) {
    if (!isVertical()) return w16;
    return Math.round(w16 * (940 / 1920));
  }

  function mapFont(sz) {
    return Math.round(sz * (isVertical() ? 0.78 : 1.0));
  }

  function getOverlayAlpha(item, p) {
    const st = item.start_at !== undefined ? Number(item.start_at) : (item.at !== undefined ? Number(item.at) : 0.04);
    const ed = item.end_at !== undefined ? Number(item.end_at) : 1.02;
    if (p < st || p > ed) return { vis: 0, localP: 0 };
    const fi = Math.max(0.02, Number(item.fade_in !== undefined ? item.fade_in : 0.07));
    const fo = Math.max(0.02, Number(item.fade_out !== undefined ? item.fade_out : 0.06));
    const aIn = C.easeOut((p - st) / fi);
    const aOut = ed < 1.0 ? (1 - C.easeOut((p - (ed - fo)) / fo)) : 1.0;
    const localP = C.clamp((p - st) / Math.max(0.05, Math.min(1.0, ed) - st), 0, 1);
    return { vis: C.clamp(aIn * aOut, 0, 1), localP };
  }

  // 解析含【关键词】的富文本片段并绘制（支持居中/左/右对齐）
  function measureRichSegments(ctx, rawText, fontSpec) {
    ctx.font = fontSpec;
    const parts = String(rawText || '').split(/(【[^】]+】)/);
    const segs = [];
    let totalW = 0;
    parts.forEach((part) => {
      if (!part) return;
      const isKw = part.startsWith('【') && part.endsWith('】');
      const text = isKw ? part.slice(1, -1) : part;
      const w = ctx.measureText(text).width;
      segs.push({ text, isKw, w });
      totalW += w;
    });
    return { segs, totalW };
  }

  function drawRichText(ctx, rawText, x, y, fontSpec, baseColor, accentColor, align, strokeColor) {
    const { segs, totalW } = measureRichSegments(ctx, rawText, fontSpec);
    let curX = x;
    if (align === 'center') curX = x - totalW * 0.5;
    else if (align === 'right') curX = x - totalW;

    ctx.font = fontSpec;
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    const kwRects = [];

    segs.forEach((sg) => {
      if (strokeColor) {
        ctx.lineJoin = 'round';
        ctx.strokeStyle = strokeColor;
        ctx.lineWidth = 7;
        ctx.strokeText(sg.text, curX, y);
      }
      ctx.fillStyle = sg.isKw ? accentColor : baseColor;
      ctx.fillText(sg.text, curX, y);
      if (sg.isKw) {
        kwRects.push({ x: curX, y, w: sg.w });
      }
      curX += sg.w;
    });
    return { totalW, leftX: align === 'center' ? x - totalW * 0.5 : (align === 'right' ? x - totalW : x), kwRects };
  }

  // 手绘有机墨迹红圈（按 progress 0..1 平滑一笔画完）
  function drawHandCircle(ctx, cx, cy, rx, ry, progress, color, lineWidth) {
    const u = C.clamp(progress, 0, 1);
    if (u <= 0.01) return;
    const steps = 44;
    const maxStep = Math.max(2, Math.floor(steps * u));
    const startAng = -Math.PI * 0.65;
    const totalAng = Math.PI * 2.12;
    ctx.save();
    ctx.strokeStyle = color || '#E24743';
    ctx.lineWidth = lineWidth || 5.5;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.shadowColor = C.rgbaFromHex(color || '#E24743', 0.45);
    ctx.shadowBlur = 10;
    ctx.beginPath();
    for (let i = 0; i <= maxStep; i++) {
      const f = i / steps;
      const ang = startAng + f * totalAng;
      const wobble = 1 + 0.045 * Math.sin(f * Math.PI * 5.0) - 0.03 * f;
      const px = cx + Math.cos(ang) * rx * wobble;
      const py = cy + Math.sin(ang) * ry * (1 + 0.035 * Math.cos(f * Math.PI * 4.0));
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    }
    ctx.stroke();
    ctx.restore();
  }

  function drawHandUnderline(ctx, x0, x1, y, progress, color, lineWidth) {
    const u = C.easeOut(C.clamp(progress, 0, 1));
    if (u <= 0.01) return;
    const curX = C.lerp(x0, x1, u);
    ctx.save();
    ctx.strokeStyle = color || '#E24743';
    ctx.lineWidth = lineWidth || 5;
    ctx.lineCap = 'round';
    ctx.shadowColor = C.rgbaFromHex(color || '#E24743', 0.4);
    ctx.shadowBlur = 8;
    ctx.beginPath();
    ctx.moveTo(x0, y);
    ctx.quadraticCurveTo((x0 + curX) * 0.5, y - 4, curX, y + 2);
    ctx.stroke();
    ctx.restore();
  }

  function drawHandStrike(ctx, x0, x1, y, progress, color, lineWidth) {
    const u = C.easeOut(C.clamp(progress, 0, 1));
    if (u <= 0.01) return;
    const curX = C.lerp(x0, x1, u);
    ctx.save();
    ctx.strokeStyle = color || '#EE5A52';
    ctx.lineWidth = lineWidth || 6.5;
    ctx.lineCap = 'round';
    ctx.shadowColor = C.rgbaFromHex(color || '#EE5A52', 0.55);
    ctx.shadowBlur = 10;
    ctx.beginPath();
    ctx.moveTo(x0 - 8, y + 6);
    ctx.lineTo(curX + 8, C.lerp(y + 6, y - 6, u));
    ctx.stroke();
    ctx.restore();
  }

  function drawRoundedRect(ctx, x, y, w, h, r) {
    const rr = Math.min(r, w * 0.5, h * 0.5);
    ctx.beginPath();
    ctx.moveTo(x + rr, y);
    ctx.arcTo(x + w, y, x + w, y + h, rr);
    ctx.arcTo(x + w, y + h, x, y + h, rr);
    ctx.arcTo(x, y + h, x, y, rr);
    ctx.arcTo(x, y, x + w, y, rr);
    ctx.closePath();
  }

  // -------------------------------------------------------------------
  // 1. P0-1 Overlays: big_stat / callout / scroll_card
  // -------------------------------------------------------------------
  function renderBigStat(ctx, item, t, p) {
    const { vis, localP } = getOverlayAlpha(item, p);
    if (vis <= 0.01) return;

    const v = (isVertical() && item.vertical) ? item.vertical : null;
    const x = v && v.x !== undefined ? v.x : mapX(item.x !== undefined ? item.x : 960);
    const y = v && v.y !== undefined ? v.y : mapY(item.y !== undefined ? item.y : 340);
    const col = resolveColor(item.color, '#F5C36A');

    const valFrom = item.from !== undefined ? Number(item.from) : (item.value !== undefined ? Number(item.value) : 0);
    const valTo = item.to !== undefined ? Number(item.to) : (item.value !== undefined ? Number(item.value) : valFrom);
    const countSpan = Math.max(0.08, Number(item.count_dur !== undefined ? item.count_dur : 0.30));
    const rollU = C.easeOut(localP / countSpan);
    const curVal = Math.round(C.lerp(valFrom, valTo, rollU));
    const numStr = `${item.prefix || ''}${curVal}`;
    const unitStr = item.unit || '';

    const numSize = mapFont(item.size || 106);
    const unitSize = mapFont(Math.round((item.size || 106) * 0.42));
    const lblSize = mapFont(item.label_size || 30);

    const popScale = 0.86 + 0.14 * C.easeOutBack(localP / 0.16);
    ctx.save();
    ctx.globalAlpha = vis;
    ctx.translate(x, y);
    ctx.scale(popScale, popScale);

    // 数值到达峰值时的柔和脉冲光环
    if (item.badge_pulse !== false && localP >= countSpan && localP <= countSpan + 0.25) {
      const pu = (localP - countSpan) / 0.25;
      ctx.save();
      ctx.strokeStyle = C.rgbaFromHex(col, (1 - pu) * 0.65);
      ctx.lineWidth = 3.5;
      ctx.beginPath();
      ctx.arc(0, 0, numSize * (0.65 + pu * 0.85), 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }

    // 主大数字 + 单位
    ctx.font = `900 ${numSize}px 'Georgia', 'Noto Serif SC', serif`;
    const nw = ctx.measureText(numStr).width;
    ctx.font = `800 ${unitSize}px 'Noto Sans SC', 'PingFang SC', sans-serif`;
    const uw = unitStr ? ctx.measureText(unitStr).width + 6 : 0;
    const totalW = nw + uw;
    const startX = -totalW * 0.5;

    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.shadowColor = C.rgbaFromHex(col, 0.38);
    ctx.shadowBlur = 24;

    ctx.font = `900 ${numSize}px 'Georgia', 'Noto Serif SC', serif`;
    ctx.strokeStyle = 'rgba(8, 12, 20, 0.92)';
    ctx.lineWidth = 9;
    ctx.lineJoin = 'round';
    ctx.strokeText(numStr, startX, 0);
    ctx.fillStyle = col;
    ctx.fillText(numStr, startX, 0);

    if (unitStr) {
      ctx.font = `800 ${unitSize}px 'Noto Sans SC', 'PingFang SC', sans-serif`;
      ctx.lineWidth = 6;
      ctx.strokeText(unitStr, startX + nw + 6, numSize * 0.14);
      ctx.fillStyle = '#FAF6EE';
      ctx.fillText(unitStr, startX + nw + 6, numSize * 0.14);
    }

    ctx.shadowBlur = 0;
    if (item.label) {
      ctx.font = `800 ${lblSize}px 'Noto Sans SC', 'PingFang SC', sans-serif`;
      ctx.textAlign = 'center';
      ctx.strokeStyle = 'rgba(8, 12, 20, 0.9)';
      ctx.lineWidth = 6;
      ctx.strokeText(item.label, 0, numSize * 0.66);
      ctx.fillStyle = item.label_color ? resolveColor(item.label_color) : '#F5F1E8';
      ctx.fillText(item.label, 0, numSize * 0.66);
    }
    if (item.sub) {
      ctx.font = `600 ${Math.round(lblSize * 0.72)}px 'Noto Sans SC', 'PingFang SC', sans-serif`;
      ctx.textAlign = 'center';
      ctx.fillStyle = 'rgba(220, 226, 236, 0.78)';
      ctx.fillText(item.sub, 0, numSize * 0.66 + lblSize * 1.12);
    }
    ctx.restore();
  }

  function drawArcText(ctx, text, cx, cy, radius, fontSpec, color, strokeColor) {
    const chars = Array.from(String(text || '').replace(/[【】]/g, ''));
    if (!chars.length) return;
    ctx.save();
    ctx.font = fontSpec;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    const charWidths = chars.map((ch) => ctx.measureText(ch).width + 4);
    const totalArcLen = charWidths.reduce((a, b) => a + b, 0);
    const totalAngle = totalArcLen / Math.max(120, radius);
    let ang = -Math.PI * 0.5 - totalAngle * 0.5;
    for (let i = 0; i < chars.length; i++) {
      const step = charWidths[i] / Math.max(120, radius);
      const midAng = ang + step * 0.5;
      ctx.save();
      ctx.translate(cx + Math.cos(midAng) * radius, cy + Math.sin(midAng) * radius);
      ctx.rotate(midAng + Math.PI * 0.5);
      if (strokeColor) {
        ctx.strokeStyle = strokeColor;
        ctx.lineWidth = 7;
        ctx.lineJoin = 'round';
        ctx.strokeText(chars[i], 0, 0);
      }
      ctx.fillStyle = color;
      ctx.fillText(chars[i], 0, 0);
      ctx.restore();
      ang += step;
    }
    ctx.restore();
  }

  function renderCallout(ctx, item, t, p) {
    const { vis, localP } = getOverlayAlpha(item, p);
    if (vis <= 0.01) return;

    const v = (isVertical() && item.vertical) ? item.vertical : null;
    const x = v && v.x !== undefined ? v.x : mapX(item.x !== undefined ? item.x : 960);
    const y = v && v.y !== undefined ? v.y : mapY(item.y !== undefined ? item.y : 260);
    const size = mapFont(item.size || 54);
    const align = item.align || 'center';
    const baseCol = resolveColor(item.color, '#FAF6EE');
    const accentCol = resolveColor(item.accent, '#F5C36A');
    const serif = item.serif !== false;
    const fontFamily = serif
      ? "'Noto Serif SC', 'Songti SC', 'STSong', serif"
      : "'Noto Sans SC', 'PingFang SC', 'Microsoft YaHei', sans-serif";
    const fontSpec = `900 ${size}px ${fontFamily}`;

    const slideY = (1 - C.easeOut(localP / 0.16)) * 18;
    ctx.save();
    ctx.globalAlpha = vis;

    if (item.arc_radius && Number(item.arc_radius) > 80) {
      const r = Number(item.arc_radius) * (isVertical() ? 0.72 : 1.0);
      drawArcText(ctx, item.text, x, y + r + slideY, r, fontSpec, baseCol, 'rgba(8, 12, 20, 0.9)');
      ctx.restore();
      return;
    }

    const measured = measureRichSegments(ctx, item.text, fontSpec);
    const padX = 28, padY = 16;
    const leftX = align === 'center' ? x - measured.totalW * 0.5 : (align === 'right' ? x - measured.totalW : x);

    if (item.emphasis === 'box') {
      const boxH = item.sub ? size * 2.15 : size * 1.45;
      ctx.save();
      drawRoundedRect(ctx, leftX - padX, y + slideY - size * 0.72 - padY * 0.4, measured.totalW + padX * 2, boxH + padY * 0.8, 14);
      ctx.fillStyle = 'rgba(10, 15, 25, 0.76)';
      ctx.fill();
      ctx.strokeStyle = C.rgbaFromHex(accentCol, 0.52);
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.restore();
    }

    const drawn = drawRichText(ctx, item.text, x, y + slideY, fontSpec, baseCol, accentCol, align, 'rgba(8, 12, 20, 0.88)');

    if (item.sub) {
      const subSize = Math.round(size * 0.54);
      const subFont = `700 ${subSize}px 'Noto Sans SC', 'PingFang SC', sans-serif`;
      drawRichText(ctx, item.sub, x, y + slideY + size * 0.96, subFont, 'rgba(232, 236, 242, 0.86)', accentCol, align, 'rgba(8, 12, 20, 0.82)');
    }

    const empAt = item.emphasis_at !== undefined ? Number(item.emphasis_at) : 0.20;
    const empProg = C.clamp((localP - empAt) / 0.24, 0, 1);
    const empCol = resolveColor(item.emphasis_color, '#E24743');
    if (empProg > 0.01) {
      // 如果文本里有【关键词】，圈注/下划线优先精准套在关键词上，否则套在整行上
      const targetRect = drawn.kwRects.length
        ? { x: drawn.kwRects[0].x, w: drawn.kwRects[0].w }
        : { x: drawn.leftX, w: drawn.totalW };
      if (item.emphasis === 'underline') {
        drawHandUnderline(ctx, targetRect.x - 4, targetRect.x + targetRect.w + 4, y + slideY + size * 0.56, empProg, empCol, 5);
      } else if (item.emphasis === 'circle') {
        drawHandCircle(ctx, targetRect.x + targetRect.w * 0.5, y + slideY, targetRect.w * 0.62 + 14, size * 0.72, empProg, empCol, 5);
      } else if (item.emphasis === 'strike') {
        drawHandStrike(ctx, targetRect.x, targetRect.x + targetRect.w, y + slideY, empProg, empCol, 6.5);
      }
    }
    ctx.restore();
  }

  function renderScrollCard(ctx, item, t, p) {
    const { vis, localP } = getOverlayAlpha(item, p);
    if (vis <= 0.01) return;

    const v = (isVertical() && item.vertical) ? item.vertical : null;
    const cx = v && v.x !== undefined ? v.x : mapX(item.x !== undefined ? item.x : 960);
    const cy = v && v.y !== undefined ? v.y : mapY(item.y !== undefined ? item.y : 520);
    const targetW = v && v.w ? v.w : (isVertical() ? Math.min(900, Math.round((item.w || 880) * 0.92)) : (item.w || 880));
    const targetH = v && v.h ? v.h : (isVertical() ? Math.round((item.h || 400) * 0.92) : (item.h || 400));
    const theme = item.theme || 'parchment';

    // 卷轴从中央向左右平滑展开
    const unfurl = C.easeOut(localP / 0.24);
    const curW = Math.max(48, targetW * unfurl);
    const left = cx - curW * 0.5;
    const top = cy - targetH * 0.5;

    ctx.save();
    ctx.globalAlpha = vis;

    // 外阴影
    ctx.shadowColor = 'rgba(0, 0, 0, 0.72)';
    ctx.shadowBlur = 36;
    ctx.shadowOffsetY = 14;

    if (theme === 'dossier') {
      drawRoundedRect(ctx, left, top, curW, targetH, 16);
      const bg = ctx.createLinearGradient(left, top, left, top + targetH);
      bg.addColorStop(0, 'rgba(18, 26, 40, 0.94)');
      bg.addColorStop(1, 'rgba(10, 15, 24, 0.96)');
      ctx.fillStyle = bg;
      ctx.fill();
      ctx.shadowColor = 'transparent';
      ctx.shadowBlur = 0;
      ctx.shadowOffsetY = 0;
      ctx.strokeStyle = 'rgba(245, 195, 106, 0.45)';
      ctx.lineWidth = 2;
      ctx.stroke();
    } else {
      // 古籍暖金宣纸卷轴
      const paperG = ctx.createLinearGradient(left, top, left + curW, top);
      paperG.addColorStop(0, '#C79B59');
      paperG.addColorStop(0.08, '#E6C68C');
      paperG.addColorStop(0.5, '#F4DFB4');
      paperG.addColorStop(0.92, '#E6C68C');
      paperG.addColorStop(1, '#C79B59');
      ctx.fillStyle = paperG;
      ctx.fillRect(left, top, curW, targetH);
      ctx.shadowColor = 'transparent';
      ctx.shadowBlur = 0;
      ctx.shadowOffsetY = 0;

      // 内细金框线
      ctx.strokeStyle = 'rgba(116, 76, 30, 0.42)';
      ctx.lineWidth = 2;
      ctx.strokeRect(left + 14, top + 14, Math.max(0, curW - 28), targetH - 28);

      // 左右木质卷轴轴杆
      const rodW = 20;
      [left - rodW * 0.5, left + curW - rodW * 0.5].forEach((rx) => {
        const rg = ctx.createLinearGradient(rx, top, rx + rodW, top);
        rg.addColorStop(0, '#5E3B16');
        rg.addColorStop(0.45, '#C89248');
        rg.addColorStop(1, '#4A2C0E');
        ctx.fillStyle = rg;
        drawRoundedRect(ctx, rx, top - 16, rodW, targetH + 32, 6);
        ctx.fill();
      });
    }

    // 顶部眉标与文献名（位于卷轴上方，不随卷轴裁切）
    if (item.header) {
      ctx.font = `700 ${mapFont(22)}px 'Noto Sans SC', sans-serif`;
      ctx.textAlign = 'center';
      ctx.fillStyle = 'rgba(245, 195, 106, 0.88)';
      ctx.fillText(item.header, cx, top - 62);
    }
    if (item.title) {
      ctx.font = `900 ${mapFont(34)}px 'Noto Serif SC', 'Songti SC', serif`;
      ctx.textAlign = 'center';
      ctx.strokeStyle = 'rgba(8, 12, 20, 0.85)';
      ctx.lineWidth = 6;
      ctx.strokeText(item.title, cx, top - 24);
      ctx.fillStyle = '#FAF6EE';
      ctx.fillText(item.title, cx, top - 24);
    }

    // 裁切至当前展开区域绘制正文与手绘红圈
    ctx.save();
    ctx.beginPath();
    ctx.rect(left + 12, top + 8, Math.max(0, curW - 24), targetH - 16);
    ctx.clip();

    const lines = Array.isArray(item.lines) ? item.lines : [];
    const textCol = theme === 'dossier' ? '#F5F1E8' : '#3A2310';
    const accentCol = theme === 'dossier' ? '#F5C36A' : '#9E2A1E';
    const lineSz = mapFont(item.line_size || (lines.length > 3 ? 34 : 44));
    const lineGap = lineSz * 1.52;
    const totalTextH = Math.max(0, (lines.length - 1) * lineGap);
    const startY = cy - totalTextH * 0.5 - (item.footer ? 14 : 0);
    const fontSpec = `900 ${lineSz}px 'Noto Serif SC', 'Songti SC', serif`;

    const circleWord = String(item.circle_word || '').trim();
    const circleAt = item.circle_at !== undefined ? Number(item.circle_at) : 0.42;
    const circleProg = C.clamp((localP - circleAt) / 0.22, 0, 1);

    lines.forEach((ln, li) => {
      const lineReveal = C.easeOut((localP - (0.14 + li * 0.08)) / 0.16);
      if (lineReveal <= 0.01) return;
      const ly = startY + li * lineGap;
      ctx.save();
      ctx.globalAlpha = vis * lineReveal;
      const drawn = drawRichText(ctx, ln, cx, ly, fontSpec, textCol, accentCol, 'center', null);
      if (circleWord && circleProg > 0.01) {
        const plain = String(ln).replace(/[【】]/g, '');
        const pos = plain.indexOf(circleWord);
        if (pos >= 0) {
          ctx.font = fontSpec;
          const prefixW = ctx.measureText(plain.slice(0, pos)).width;
          const wordW = ctx.measureText(circleWord).width;
          const wCx = drawn.leftX + prefixW + wordW * 0.5;
          drawHandCircle(ctx, wCx, ly, wordW * 0.60 + 10, lineSz * 0.72, circleProg, '#C93024', 4.8);
        }
      }
      ctx.restore();
    });

    if (item.footer) {
      ctx.font = `600 ${mapFont(22)}px 'Noto Serif SC', serif`;
      ctx.textAlign = 'center';
      ctx.fillStyle = theme === 'dossier' ? 'rgba(245, 195, 106, 0.72)' : 'rgba(92, 58, 26, 0.75)';
      ctx.fillText(item.footer, cx, top + targetH - 34);
    }

    // 角落朱红印章
    if (item.seal && localP > 0.30) {
      const sealA = C.easeOut((localP - 0.30) / 0.15);
      const sx = left + targetW - 76;
      const sy = top + targetH - 112;
      ctx.save();
      ctx.globalAlpha = vis * sealA * 0.88;
      ctx.strokeStyle = '#B82920';
      ctx.lineWidth = 3;
      drawRoundedRect(ctx, sx, sy, 36, 72, 4);
      ctx.stroke();
      ctx.fillStyle = '#B82920';
      ctx.font = `900 20px 'Noto Serif SC', 'Songti SC', serif`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      const sealChars = Array.from(String(item.seal)).slice(0, 2);
      sealChars.forEach((ch, ci) => {
        ctx.fillText(ch, sx + 18, sy + 22 + ci * 28);
      });
      ctx.restore();
    }

    ctx.restore();
    ctx.restore();
  }

  // -------------------------------------------------------------------
  // 2. P0-2 Stroke Paths: 路线、因果箭头、等高线、起终点标点与打叉/打勾
  // -------------------------------------------------------------------
  function drawMarkerIcon(ctx, x, y, kind, color, label, popU) {
    const sc = C.easeOutBack(C.clamp(popU, 0, 1));
    if (sc <= 0.01) return;
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(sc, sc);
    if (kind === 'cross') {
      ctx.fillStyle = 'rgba(200, 48, 42, 0.9)';
      ctx.beginPath(); ctx.arc(0, 0, 26, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = '#FFF5EE'; ctx.lineWidth = 5; ctx.lineCap = 'round';
      ctx.beginPath(); ctx.moveTo(-11, -11); ctx.lineTo(11, 11); ctx.moveTo(11, -11); ctx.lineTo(-11, 11); ctx.stroke();
    } else if (kind === 'check') {
      ctx.fillStyle = 'rgba(46, 178, 128, 0.92)';
      ctx.beginPath(); ctx.arc(0, 0, 26, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = '#FFFDF5'; ctx.lineWidth = 5; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
      ctx.beginPath(); ctx.moveTo(-11, 1); ctx.lineTo(-3, 10); ctx.lineTo(12, -9); ctx.stroke();
    } else if (kind === 'ring') {
      ctx.strokeStyle = color; ctx.lineWidth = 4;
      ctx.beginPath(); ctx.arc(0, 0, 16, 0, Math.PI * 2); ctx.stroke();
      ctx.fillStyle = color;
      ctx.beginPath(); ctx.arc(0, 0, 6, 0, Math.PI * 2); ctx.fill();
    } else {
      ctx.fillStyle = color;
      ctx.beginPath(); ctx.arc(0, 0, 9, 0, Math.PI * 2); ctx.fill();
    }
    if (label) {
      ctx.font = `800 ${mapFont(26)}px 'Noto Sans SC', 'PingFang SC', sans-serif`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'bottom';
      ctx.strokeStyle = 'rgba(8, 12, 20, 0.9)'; ctx.lineWidth = 6;
      ctx.strokeText(label, 0, -28);
      ctx.fillStyle = '#FAF6EE';
      ctx.fillText(label, 0, -28);
    }
    ctx.restore();
  }

  function renderStrokePaths(ctx, paths, t, p) {
    if (!Array.isArray(paths) || !paths.length) return;
    paths.forEach((sp) => {
      const { vis, localP } = getOverlayAlpha(sp, p);
      if (vis <= 0.01) return;

      // 可选地图等高线装饰背景
      if (sp.contours) {
        const ct = sp.contours;
        const cx = mapX(ct.cx !== undefined ? ct.cx : 960);
        const cy = mapY(ct.cy !== undefined ? ct.cy : 560);
        const rings = ct.rings || 5;
        ctx.save();
        ctx.globalAlpha = vis * (ct.alpha || 0.20);
        ctx.strokeStyle = resolveColor(ct.color, '#7EC8D8');
        ctx.lineWidth = 1.6;
        for (let r = 1; r <= rings; r++) {
          ctx.beginPath();
          ctx.ellipse(cx, cy, r * (isVertical() ? 78 : 130), r * (isVertical() ? 54 : 68), -0.18, 0, Math.PI * 2);
          ctx.stroke();
        }
        ctx.restore();
      }

      const rawPts = sp.points || [];
      if (rawPts.length < 2) return;
      const pts = rawPts.map((pt) => [mapX(pt[0]), mapY(pt[1])]);

      // 计算总弧长并按 progress 截取已画出的部分
      const segLens = [];
      let totalLen = 0;
      for (let i = 0; i < pts.length - 1; i++) {
        const d = Math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]);
        segLens.push(d);
        totalLen += d;
      }
      if (totalLen < 1) return;

      const drawSpan = Math.max(0.08, Number(sp.draw_span !== undefined ? sp.draw_span : 0.45));
      const drawU = C.easeInOut(C.clamp(localP / drawSpan, 0, 1));
      const targetLen = totalLen * drawU;
      const col = resolveColor(sp.color, '#F5C36A');

      const partialPts = [pts[0]];
      let acc = 0;
      let tipAngle = 0;
      for (let i = 0; i < segLens.length; i++) {
        const sl = segLens[i];
        if (acc + sl <= targetLen) {
          partialPts.push(pts[i + 1]);
          tipAngle = Math.atan2(pts[i + 1][1] - pts[i][1], pts[i + 1][0] - pts[i][0]);
          acc += sl;
        } else {
          const rem = Math.max(0, targetLen - acc) / Math.max(1e-5, sl);
          const nx = C.lerp(pts[i][0], pts[i + 1][0], rem);
          const ny = C.lerp(pts[i][1], pts[i + 1][1], rem);
          partialPts.push([nx, ny]);
          tipAngle = Math.atan2(pts[i + 1][1] - pts[i][1], pts[i + 1][0] - pts[i][0]);
          break;
        }
      }

      ctx.save();
      ctx.globalAlpha = vis;
      ctx.strokeStyle = col;
      ctx.lineWidth = sp.width || 5;
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';
      if (sp.dashed) {
        ctx.setLineDash(Array.isArray(sp.dashed) ? sp.dashed : [16, 12]);
      }
      if (sp.glow !== false) {
        ctx.shadowColor = C.rgbaFromHex(col, 0.55);
        ctx.shadowBlur = 14;
      }

      ctx.beginPath();
      ctx.moveTo(partialPts[0][0], partialPts[0][1]);
      for (let i = 1; i < partialPts.length; i++) {
        ctx.lineTo(partialPts[i][0], partialPts[i][1]);
      }
      ctx.stroke();
      ctx.setLineDash([]);

      const tip = partialPts[partialPts.length - 1];
      if (sp.arrow && drawU > 0.05) {
        const aw = (sp.width || 5) * 3.2;
        ctx.save();
        ctx.translate(tip[0], tip[1]);
        ctx.rotate(tipAngle);
        ctx.fillStyle = col;
        ctx.beginPath();
        ctx.moveTo(aw * 0.4, 0);
        ctx.lineTo(-aw * 0.75, -aw * 0.52);
        ctx.lineTo(-aw * 0.45, 0);
        ctx.lineTo(-aw * 0.75, aw * 0.52);
        ctx.closePath();
        ctx.fill();
        ctx.restore();
      }

      if (sp.brush_tip && drawU > 0.02 && drawU < 0.99) {
        const g = ctx.createRadialGradient(tip[0], tip[1], 2, tip[0], tip[1], 28);
        g.addColorStop(0, '#FFF8DF');
        g.addColorStop(0.4, C.rgbaFromHex(col, 0.75));
        g.addColorStop(1, C.rgbaFromHex(col, 0));
        ctx.fillStyle = g;
        ctx.beginPath(); ctx.arc(tip[0], tip[1], 28, 0, Math.PI * 2); ctx.fill();
      }

      if (sp.start_marker) {
        drawMarkerIcon(ctx, pts[0][0], pts[0][1], sp.start_marker, col, sp.start_label, localP / 0.14);
      }
      if (sp.end_marker && drawU >= 0.92) {
        const endPop = (localP - drawSpan * 0.92) / 0.14;
        drawMarkerIcon(ctx, pts[pts.length - 1][0], pts[pts.length - 1][1], sp.end_marker, col, sp.end_label, endPop);
      }
      ctx.restore();
    });
  }

  // -------------------------------------------------------------------
  // 3. P1-1 Crowd Simulation: 10~150 人阵营矩阵/同心圆/分组转化
  // -------------------------------------------------------------------
  function buildCrowdLayout(count, stage, bx, by, bw, bh) {
    const layout = stage.layout || 'grid';
    const groups = Array.isArray(stage.groups) && stage.groups.length
      ? stage.groups
      : [{ count, color: 'slate' }];

    // 展开每个个体的目标阵营与姿态
    const meta = [];
    groups.forEach((g, gi) => {
      const n = Math.max(0, Number(g.count) || 0);
      for (let k = 0; k < n && meta.length < count; k++) {
        meta.push({
          groupIdx: gi,
          idxInGroup: k,
          groupCount: n,
          color: resolveColor(g.color, '#8EA0B8'),
          raise: !!g.raise_hand,
          halo: !!g.halo,
        });
      }
    });
    while (meta.length < count) {
      meta.push({ groupIdx: groups.length - 1, idxInGroup: 0, groupCount: 1, color: '#8EA0B8', raise: false, halo: false });
    }

    const positions = new Array(count);
    const groupHeaders = [];
    const rng = C.mkRng(19340101 + count * 17);

    if (layout === 'scatter') {
      for (let i = 0; i < count; i++) {
        positions[i] = {
          x: bx + (0.06 + rng() * 0.88) * bw,
          y: by + (0.12 + rng() * 0.78) * bh,
          ...meta[i],
        };
      }
    } else if (layout === 'ring') {
      const cx = bx + bw * 0.5;
      const cy = by + bh * 0.52;
      const rings = count > 45 ? 3 : (count > 16 ? 2 : 1);
      const baseRx = bw * (isVertical() ? 0.34 : 0.24);
      const baseRy = bh * (isVertical() ? 0.26 : 0.24);
      let cursor = 0;
      for (let r = 0; r < rings && cursor < count; r++) {
        const share = r === rings - 1 ? (count - cursor) : Math.max(8, Math.round(count * (0.24 + r * 0.14)));
        const nRing = Math.min(count - cursor, share);
        const rx = baseRx + r * (bw * 0.12);
        const ry = baseRy + r * (bh * 0.12);
        for (let k = 0; k < nRing; k++) {
          const ang = (k / nRing) * Math.PI * 2 - Math.PI * 0.5;
          positions[cursor] = {
            x: cx + Math.cos(ang) * rx,
            y: cy + Math.sin(ang) * ry,
            ...meta[cursor],
          };
          cursor++;
        }
      }
    } else {
      // grid / split: 按阵营分块横向排布，保持 100 人矩阵整齐且一目了然
      const activeGroups = groups.filter((g) => (Number(g.count) || 0) > 0);
      const gapW = activeGroups.length > 1 ? Math.min(54, bw * 0.045) : 0;
      const usableW = bw - gapW * Math.max(0, activeGroups.length - 1);
      const rows = stage.rows || (count >= 60 ? 5 : (count >= 24 ? 4 : Math.max(2, Math.ceil(Math.sqrt(count * 0.5)))));
      const totalCols = activeGroups.reduce((acc, g) => acc + Math.max(1, Math.ceil((Number(g.count) || 1) / rows)), 0);

      let cursor = 0;
      let colCursor = 0;
      activeGroups.forEach((g, gi) => {
        const n = Math.min(count - cursor, Math.max(0, Number(g.count) || 0));
        const gCols = Math.max(1, Math.ceil(n / rows));
        const blockX = bx + (colCursor / Math.max(1, totalCols)) * usableW + gi * gapW;
        const blockW = (gCols / Math.max(1, totalCols)) * usableW;
        const cellW = blockW / Math.max(1, gCols);
        const cellH = bh / Math.max(1, rows);

        if (g.label) {
          groupHeaders.push({
            x: blockX + blockW * 0.5,
            y: by - (isVertical() ? 42 : 48),
            label: g.label,
            sub: g.label_sub || '',
            color: resolveColor(g.color, '#F5C36A'),
          });
        }

        for (let k = 0; k < n; k++) {
          const r = Math.floor(k / gCols);
          const c = k % gCols;
          positions[cursor] = {
            x: blockX + (c + 0.5) * cellW,
            y: by + (r + 0.5) * cellH,
            ...meta[cursor],
          };
          cursor++;
        }
        colCursor += gCols;
      });
    }
    return { positions, groupHeaders };
  }

  function drawMiniAgent(ctx, x, y, sc, color, raiseAmt, t, idx) {
    const bob = Math.sin(t * 3.4 + idx * 0.7) * 1.4 * sc;
    ctx.save();
    ctx.translate(x, y + bob);
    ctx.scale(sc, sc);

    // 柔和阵营底光
    ctx.fillStyle = C.rgbaFromHex(color, 0.24);
    ctx.beginPath(); ctx.ellipse(0, 14, 11, 4.5, 0, 0, Math.PI * 2); ctx.fill();

    // 剪影身体 + 彩色轮廓高光
    ctx.fillStyle = '#0D131F';
    ctx.strokeStyle = color;
    ctx.lineWidth = 2.2;

    // 头部
    ctx.beginPath(); ctx.arc(0, -13, 6.2, 0, Math.PI * 2); ctx.fill(); ctx.stroke();

    // 躯干与双腿
    ctx.beginPath();
    ctx.moveTo(-6, -5);
    ctx.lineTo(6, -5);
    ctx.lineTo(8, 7);
    ctx.lineTo(4, 14);
    ctx.lineTo(1.5, 14);
    ctx.lineTo(0, 8);
    ctx.lineTo(-1.5, 14);
    ctx.lineTo(-4, 14);
    ctx.lineTo(-8, 7);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // 阵营领巾/标识点色
    ctx.fillStyle = color;
    ctx.fillRect(-5.5, -5.8, 11, 3.2);

    // 举手表态动作
    if (raiseAmt > 0.05) {
      ctx.strokeStyle = color;
      ctx.lineWidth = 2.6;
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(6, -2);
      ctx.lineTo(10, C.lerp(4, -18, raiseAmt));
      ctx.stroke();
    }
    ctx.restore();
  }

  function renderCrowdSim(ctx, crowd, t, p) {
    if (!crowd || typeof crowd !== 'object') return;
    const { vis } = getOverlayAlpha(crowd, p);
    if (vis <= 0.01) return;

    const count = C.clamp(Number(crowd.count) || 50, 4, 160);
    const stages = Array.isArray(crowd.stages) && crowd.stages.length
      ? crowd.stages.slice().sort((a, b) => (a.at || 0) - (b.at || 0))
      : [{ at: 0, layout: 'grid', groups: [{ count, color: 'gold' }] }];

    const b = crowd.bounds || {};
    const bx = isVertical() ? 76 : (b.x !== undefined ? b.x : 180);
    const by = isVertical() ? 660 : (b.y !== undefined ? b.y : 420);
    const bw = isVertical() ? (C.W - 152) : (b.w !== undefined ? b.w : 1560);
    const bh = isVertical() ? 640 : (b.h !== undefined ? b.h : 460);

    // 找到当前所处的阶段区间
    let s0 = stages[0], s1 = stages[0];
    let stageU = 1.0;
    for (let i = 0; i < stages.length; i++) {
      const at = Number(stages[i].at !== undefined ? stages[i].at : (i / Math.max(1, stages.length - 1)));
      if (p >= at) {
        s0 = i > 0 ? stages[i - 1] : stages[0];
        s1 = stages[i];
        const transDur = Math.max(0.06, Number(s1.transition_span || 0.14));
        stageU = i === 0 ? 1.0 : C.easeInOut(C.clamp((p - at) / transDur, 0, 1));
      }
    }

    const lay0 = buildCrowdLayout(count, s0, bx, by, bw, bh);
    const lay1 = buildCrowdLayout(count, s1, bx, by, bw, bh);

    // 地面参考线 + 顶部阵列说明
    ctx.save();
    ctx.globalAlpha = vis;
    if (s1.layout !== 'scatter') {
      ctx.strokeStyle = 'rgba(245, 195, 106, 0.22)';
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(bx, by - 14);
      ctx.lineTo(bx + bw, by - 14);
      ctx.stroke();
    }

    const agentScale = count > 80 ? (isVertical() ? 0.72 : 0.92) : (count > 35 ? (isVertical() ? 0.92 : 1.15) : 1.38);
    let deltaSumX = 0, deltaSumY = 0, deltaCount = 0;

    for (let i = 0; i < count; i++) {
      const a0 = lay0.positions[i];
      const a1 = lay1.positions[i];
      const staggerU = C.easeInOut(C.clamp((stageU - (i % 7) * 0.02) / 0.86, 0, 1));
      const x = C.lerp(a0.x, a1.x, staggerU);
      const y = C.lerp(a0.y, a1.y, staggerU);
      const col = a0.color === a1.color ? a1.color : C.mixRGB(a0.color, a1.color, staggerU);
      const raiseAmt = C.lerp(a0.raise ? 1 : 0, a1.raise ? 1 : 0, staggerU);
      if (a0.color !== a1.color) {
        deltaSumX += x; deltaSumY += y; deltaCount++;
      }
      drawMiniAgent(ctx, x, y, agentScale, col, raiseAmt, t, i);
    }

    // 阵营转化高亮光环（如 +8 人从红转黄）
    if (s1.highlight_delta && deltaCount > 0 && stageU > 0.15) {
      const dcx = deltaSumX / deltaCount;
      const dcy = deltaSumY / deltaCount;
      const pulse = 0.85 + 0.15 * Math.sin(t * 5.0);
      const rad = Math.max(70, Math.min(200, Math.sqrt(deltaCount) * 44)) * pulse;
      ctx.save();
      const rg = ctx.createRadialGradient(dcx, dcy, 8, dcx, dcy, rad);
      rg.addColorStop(0, 'rgba(245, 195, 106, 0.26)');
      rg.addColorStop(0.75, 'rgba(245, 195, 106, 0.08)');
      rg.addColorStop(1, 'rgba(245, 195, 106, 0)');
      ctx.fillStyle = rg;
      ctx.beginPath(); ctx.arc(dcx, dcy, rad, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = 'rgba(245, 195, 106, 0.72)';
      ctx.lineWidth = 2.5;
      ctx.beginPath(); ctx.arc(dcx, dcy, rad * 0.86, 0, Math.PI * 2); ctx.stroke();

      ctx.font = `900 ${mapFont(38)}px 'Georgia', serif`;
      ctx.textAlign = 'center';
      ctx.fillStyle = '#F5C36A';
      ctx.strokeStyle = 'rgba(8, 12, 20, 0.9)'; ctx.lineWidth = 6;
      ctx.strokeText(String(s1.highlight_delta), dcx, dcy - rad * 0.92);
      ctx.fillText(String(s1.highlight_delta), dcx, dcy - rad * 0.92);
      ctx.restore();
    }

    // 阵营列标头
    lay1.groupHeaders.forEach((gh) => {
      ctx.save();
      ctx.globalAlpha = vis * C.easeOut(stageU / 0.6);
      ctx.font = `900 ${mapFont(34)}px 'Noto Sans SC', 'PingFang SC', sans-serif`;
      ctx.textAlign = 'center';
      ctx.strokeStyle = 'rgba(8, 12, 20, 0.92)'; ctx.lineWidth = 7;
      ctx.strokeText(gh.label, gh.x, gh.y);
      ctx.fillStyle = gh.color;
      ctx.fillText(gh.label, gh.x, gh.y);
      if (gh.sub) {
        ctx.font = `700 ${mapFont(20)}px 'Noto Sans SC', sans-serif`;
        ctx.fillStyle = 'rgba(232, 236, 242, 0.82)';
        ctx.fillText(gh.sub, gh.x, gh.y + mapFont(28));
      }
      ctx.restore();
    });

    // 同心圆中心核心大字（如「70人 怎么还是没举手？」）
    if (s1.center_text) {
      ctx.save();
      ctx.globalAlpha = vis * C.easeOut(stageU / 0.55);
      const fontSpec = `900 ${mapFont(46)}px 'Noto Serif SC', 'Songti SC', serif`;
      drawRichText(ctx, s1.center_text, bx + bw * 0.5, by + bh * 0.50, fontSpec, '#FAF6EE', '#59C9FF', 'center', 'rgba(8, 12, 20, 0.9)');
      if (s1.center_sub) {
        const subFont = `700 ${mapFont(28)}px 'Noto Sans SC', sans-serif`;
        drawRichText(ctx, s1.center_sub, bx + bw * 0.5, by + bh * 0.50 + mapFont(54), subFont, 'rgba(240, 234, 224, 0.88)', '#F5C36A', 'center', 'rgba(8, 12, 20, 0.86)');
      }
      ctx.restore();
    }
    ctx.restore();
  }

  // -------------------------------------------------------------------
  // 4. P1-1 Compare Cards: 多栏量化落差对比（bars / stacks / bowls）
  // -------------------------------------------------------------------
  function renderCompare(ctx, cmp, t, p) {
    if (!cmp || !Array.isArray(cmp.items) || !cmp.items.length) return;
    const { vis, localP } = getOverlayAlpha(cmp, p);
    if (vis <= 0.01) return;

    const items = cmp.items;
    const style = cmp.style || 'bars';
    const x0 = isVertical() ? 84 : (cmp.x !== undefined ? cmp.x : 220);
    const y0 = isVertical() ? 720 : (cmp.y !== undefined ? cmp.y : 490);
    const totalW = isVertical() ? (C.W - 168) : (cmp.w !== undefined ? cmp.w : 1480);
    const totalH = isVertical() ? 520 : (cmp.h !== undefined ? cmp.h : 340);
    const gap = isVertical() ? 24 : 44;
    const colW = (totalW - gap * (items.length - 1)) / items.length;
    const growU = C.easeOut(localP / 0.34);

    ctx.save();
    ctx.globalAlpha = vis;

    items.forEach((it, idx) => {
      const cx = x0 + idx * (colW + gap) + colW * 0.5;
      const col = resolveColor(it.color, idx === 0 ? '#F5C36A' : (idx === 1 ? '#59C9FF' : '#EE5A52'));
      const vStart = it.from_value !== undefined ? Number(it.from_value) : 0;
      const vEnd = C.clamp(Number(it.value !== undefined ? it.value : 0.6), 0.02, 1.0);
      const curV = C.lerp(vStart, vEnd, growU);
      const baseY = y0 + totalH * 0.72;

      if (style === 'bowls') {
        const bw = Math.min(colW * 0.78, 280);
        const bh = bw * 0.38;
        // 碗中米/资源堆起高度随 curV 变化
        const heapH = bh * 1.15 * curV;
        ctx.save();
        const heapG = ctx.createLinearGradient(cx, baseY - heapH, cx, baseY);
        heapG.addColorStop(0, '#FFF3D4');
        heapG.addColorStop(1, col);
        ctx.fillStyle = heapG;
        ctx.beginPath();
        ctx.moveTo(cx - bw * 0.44, baseY);
        ctx.quadraticCurveTo(cx, baseY - heapH * 1.9, cx + bw * 0.44, baseY);
        ctx.closePath();
        ctx.fill();

        // 瓷碗主体剪影 + 暖金描边
        ctx.fillStyle = '#182230';
        ctx.strokeStyle = 'rgba(245, 224, 186, 0.72)';
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(cx - bw * 0.5, baseY);
        ctx.quadraticCurveTo(cx - bw * 0.42, baseY + bh, cx, baseY + bh);
        ctx.quadraticCurveTo(cx + bw * 0.42, baseY + bh, cx + bw * 0.5, baseY);
        ctx.closePath();
        ctx.fill(); ctx.stroke();
        ctx.restore();
      } else if (style === 'stacks') {
        const coinW = Math.min(colW * 0.54, 170);
        const maxCoins = Math.max(1, Math.round(curV * 12));
        for (let ci = 0; ci < maxCoins; ci++) {
          const cy = baseY - ci * 18;
          ctx.fillStyle = ci === maxCoins - 1 ? '#FFE7A3' : col;
          ctx.strokeStyle = 'rgba(12, 16, 24, 0.75)';
          ctx.lineWidth = 2;
          ctx.beginPath();
          ctx.ellipse(cx, cy, coinW * 0.5, 11, 0, 0, Math.PI * 2);
          ctx.fill(); ctx.stroke();
        }
      } else {
        // Cinema glass bar
        const barW = Math.min(colW * 0.46, 150);
        const maxH = totalH * 0.62;
        const h = Math.max(12, maxH * curV);
        ctx.fillStyle = 'rgba(255, 255, 255, 0.08)';
        drawRoundedRect(ctx, cx - barW * 0.5, baseY - maxH, barW, maxH, 10);
        ctx.fill();
        const bg = ctx.createLinearGradient(cx, baseY - h, cx, baseY);
        bg.addColorStop(0, col);
        bg.addColorStop(1, C.rgbaFromHex(col, 0.35));
        ctx.fillStyle = bg;
        drawRoundedRect(ctx, cx - barW * 0.5, baseY - h, barW, h, 10);
        ctx.fill();
      }

      // 顶部数值大标
      if (it.display_val) {
        ctx.font = `900 ${mapFont(40)}px 'Georgia', 'Noto Serif SC', serif`;
        ctx.textAlign = 'center';
        ctx.strokeStyle = 'rgba(8, 12, 20, 0.9)'; ctx.lineWidth = 6;
        ctx.strokeText(it.display_val, cx, y0 + 18);
        ctx.fillStyle = col;
        ctx.fillText(it.display_val, cx, y0 + 18);
      }

      // 底部标签与副说明
      const bowlDepth = Math.round(Math.min(colW * 0.78, 280) * 0.38);
      const lblY = baseY + (style === 'bowls' ? (bowlDepth + 34) : 42);
      ctx.font = `800 ${mapFont(30)}px 'Noto Sans SC', 'PingFang SC', sans-serif`;
      ctx.textAlign = 'center';
      ctx.strokeStyle = 'rgba(8, 12, 20, 0.9)'; ctx.lineWidth = 6;
      ctx.strokeText(it.label || '', cx, lblY);
      ctx.fillStyle = '#FAF6EE';
      ctx.fillText(it.label || '', cx, lblY);
      if (it.sub) {
        ctx.font = `600 ${mapFont(20)}px 'Noto Sans SC', sans-serif`;
        ctx.fillStyle = 'rgba(220, 228, 240, 0.8)';
        ctx.fillText(it.sub, cx, lblY + mapFont(30));
      }
    });
    ctx.restore();
  }

  // -------------------------------------------------------------------
  // 总渲染入口：由 hybrid_engine.js 在电影背景/剪影之上、颗粒之前统一调用
  // -------------------------------------------------------------------
  function renderInfographics(ctx, comp, t, p) {
    if (!comp || typeof comp !== 'object') return;
    if (comp.stroke_paths) renderStrokePaths(ctx, comp.stroke_paths, t, p);
    if (comp.crowd_sim) renderCrowdSim(ctx, comp.crowd_sim, t, p);
    if (comp.compare) renderCompare(ctx, comp.compare, t, p);
    if (Array.isArray(comp.overlays)) {
      comp.overlays.forEach((ov) => {
        if (!ov || typeof ov !== 'object') return;
        const tp = ov.type || 'callout';
        if (tp === 'big_stat') renderBigStat(ctx, ov, t, p);
        else if (tp === 'scroll_card') renderScrollCard(ctx, ov, t, p);
        else renderCallout(ctx, ov, t, p);
      });
    }
  }

  global.CineInfographicEngine = {
    renderInfographics, drawHandCircle, drawHandUnderline, drawHandStrike,
    DEFAULT_PALETTE,
  };
})(window);
