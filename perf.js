/* perf overlay: fps badge + one-line PERF report after 10s. Works for WebGL and 2D canvas. */
(function () {
  if (window.__perfInstalled) return; window.__perfInstalled = 1;
  var S = { calls: 0, tris: 0, ops: 0, glMs: 0, jsMs: 0, frames: 0, drew: 0, dirty: 0, t0: performance.now() };
  function wrap(proto, names, isGL) {
    if (!proto) return;
    names.forEach(function (fn) {
      var o = proto[fn]; if (!o || o.__perfWrapped) return;
      var w = function () {
        if (isGL) { S.calls++; try {
            var a = arguments, cnt = 0, inst = 1;
            if (fn === 'drawElements') cnt = a[1];
            else if (fn === 'drawArrays') cnt = a[2];
            else if (fn === 'drawElementsInstanced') { cnt = a[1]; inst = a[4] || 1; }
            else if (fn === 'drawArraysInstanced') { cnt = a[2]; inst = a[3] || 1; }
            if (cnt > 0) S.tris += (cnt / 3) * inst;
          } catch (e) {} }
        else { S.ops++; }
        S.dirty = 1;
        var t = performance.now();
        var r = o.apply(this, arguments);
        S.glMs += performance.now() - t;
        return r;
      };
      w.__perfWrapped = 1; proto[fn] = w;
    });
  }
  wrap(window.WebGL2RenderingContext && WebGL2RenderingContext.prototype, ['drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced'], true);
  wrap(window.WebGLRenderingContext && WebGLRenderingContext.prototype, ['drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced'], true);
  wrap(window.CanvasRenderingContext2D && CanvasRenderingContext2D.prototype,
    ['fill', 'stroke', 'fillRect', 'strokeRect', 'drawImage', 'fillText', 'strokeText', 'putImageData'], false);
  var oraf = window.requestAnimationFrame.bind(window);
  window.requestAnimationFrame = function (cb) {
    return oraf(function (t) {
      var t0 = performance.now();
      try { cb(t); } finally { S.jsMs += performance.now() - t0; S.frames++; if (S.dirty) { S.drew++; S.dirty = 0; } }
    });
  };
  var badge = document.createElement('div');
  badge.id = 'perfBadge';
  badge.style.cssText = 'position:fixed;left:6px;bottom:6px;z-index:2147483647;font:600 11px/1.2 system-ui,sans-serif;color:#fff;background:rgba(0,0,0,.55);padding:3px 6px;border-radius:6px;pointer-events:none;opacity:0;transition:opacity .3s';
  (function mount() { if (!document.body) return setTimeout(mount, 200); document.body.appendChild(badge); setTimeout(function () { badge.style.opacity = '.85'; }, 3000); })();
  function snap() {
    var el = (performance.now() - S.t0) / 1000, f = S.drew || 1;
    return { fps: (S.drew / el).toFixed(1), calls: (S.calls / f).toFixed(0), tris: (S.tris / f).toFixed(0),
             ops: (S.ops / f).toFixed(0), js: (S.jsMs / f).toFixed(1), render: (S.glMs / f).toFixed(1) };
  }
  setInterval(function () { var q = snap(); badge.textContent = q.fps + ' fps'; window.__perfLast = q; }, 500);
  setTimeout(function () {
    var s = snap();
    window.__perfLast = s;
    console.log('PERF fps=' + s.fps + ' calls=' + s.calls + ' tris=' + s.tris + ' ops=' + s.ops + ' js=' + s.js + 'ms render=' + s.render + 'ms');
  }, 10000);
})();
