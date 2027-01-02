/*
 * 計測タグ（退職代行Jobs ブリッジLP）
 * Google広告のコンバージョンは「アクセストレードのアフィリンクをクリックした時」に発火させる。
 * 成果地点（Jobsの申込完了）は広告主ドメインでタグを置けないため、PPCアフィリの定石どおり
 * アフィリンククリック＝一次CVとして計測する。
 */
(function () {
  'use strict';
  var CONVERSION_ID = 'AW-18146496318/j2FqCJyQ48gdEL6e9sxD';
  var AFFILIATE_HOST = 'h.accesstrade.net/sp/cc';

  // Microsoft Clarity（薬剤師LPと同じプロジェクト。URLで分けて見る）
  var CLARITY_ID = 'zdlhiwjbzj';
  (function (c, l, a, r, i, t, y) {
    c[a] = c[a] || function () { (c[a].q = c[a].q || []).push(arguments); };
    t = l.createElement(r); t.async = 1; t.src = 'https://www.clarity.ms/tag/' + i;
    y = l.getElementsByTagName(r)[0]; y.parentNode.insertBefore(t, y);
  })(window, document, 'clarity', 'script', CLARITY_ID);

  var lp = document.documentElement.getAttribute('data-lp') || 'main';
  var variant = (new URLSearchParams(location.search).get('s') || (lp === 'main' ? 'default' : lp)).toLowerCase();
  if (window.clarity) window.clarity('set', 'lp', lp);
  if (window.clarity) window.clarity('set', 'fv_variant', variant);

  function gtagSafe() { if (typeof window.gtag === 'function') window.gtag.apply(null, arguments); }

  document.addEventListener('click', function (event) {
    var link = event.target.closest && event.target.closest('a[href*="' + AFFILIATE_HOST + '"]');
    if (!link) return;
    var position = link.getAttribute('data-cta') || 'unknown';
    var secs = Math.round((Date.now() - startedAt) / 1000);
    gtagSafe('event', 'conversion', { send_to: CONVERSION_ID, transaction_id: '' });
    gtagSafe('event', 'affiliate_click', {
      genre: '退職代行',
      cta_position: position, fv_variant: variant, link_url: link.href, advertiser: 'taishoku_jobs', lp: lp, program: link.href.indexOf('q25a') > -1 ? 'jobs_24000' : 'jobs_24500',
      seconds_on_page: secs, max_scroll: maxScroll, template_copied: copied ? 'yes' : 'no', eta_retire: (window.jobsEta && window.jobsEta.retire) || 'none'
    });
    // Clarity：CVしたセッションだけを絞り込めるようにする
    if (window.clarity) {
      window.clarity('event', 'affiliate_click');
      window.clarity('set', 'cta_position', position);
      window.clarity('set', 'click_timing', secs < 10 ? 'under10s' : secs < 30 ? '10-30s' : secs < 90 ? '30-90s' : 'over90s');
    }
  }, true);

  // テンプレート文面のコピー（LP側から呼ぶ）
  var copied = false, startedAt = Date.now(), maxScroll = 0;
  window.jobsTemplateCopied = function (variantKey) {
    copied = true;
    gtagSafe('event', 'template_copy', { template: variantKey, fv_variant: variant });
    if (window.clarity) { window.clarity('event', 'template_copy'); window.clarity('set', 'template', variantKey); }
  };

  // セルフチェック（パワハラLP）
  window.jobsSelfCheck = function (level, count) {
    gtagSafe('event', 'self_check', { level: level, checked: count, lp: lp, fv_variant: variant });
    if (window.clarity) { window.clarity('event', 'self_check'); window.clarity('set', 'check_level', level); }
  };

  // スクロール到達率（GA4のみ）
  var depths = [25, 50, 75, 90], fired = {}, ticking = false;
  function checkDepth() {
    ticking = false;
    var doc = document.documentElement, scrollable = doc.scrollHeight - window.innerHeight;
    if (scrollable <= 0) return;
    var percent = ((window.scrollY || doc.scrollTop) / scrollable) * 100;
    if (percent > maxScroll) maxScroll = Math.min(100, Math.round(percent));
    depths.forEach(function (d) { if (!fired[d] && percent >= d) { fired[d] = true; gtagSafe('event', 'scroll_depth', { percent_scrolled: d, fv_variant: variant }); } });
  }
  window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(checkDepth); } }, { passive: true });
})();
