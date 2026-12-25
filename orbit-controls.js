// orbit-controls.js — local OrbitControls-compatible subset (offline, no CDN).
// Implements the r128 API surface this game uses: target, enableDamping,
// dampingFactor, min/maxDistance, maxPolarAngle, enablePan, autoRotate,
// autoRotateSpeed, enabled, update(). Touch: 1 finger rotate, 2 fingers
// pinch-zoom + pan. Mouse: drag rotate, wheel zoom, right-drag pan.
(function () {
  'use strict';
  if (!window.THREE) return;
  function OrbitControls(camera, domElement) {
    this.camera = camera;
    this.domElement = domElement;
    this.target = new THREE.Vector3();
    this.enableDamping = false;
    this.dampingFactor = 0.05;
    this.minDistance = 0;
    this.maxDistance = Infinity;
    this.minPolarAngle = 0;
    this.maxPolarAngle = Math.PI;
    this.enablePan = true;
    this.enableZoom = true;
    this.enableRotate = true;
    this.autoRotate = false;
    this.autoRotateSpeed = 2.0;
    this.enabled = true;
    this._sphDelta = new THREE.Spherical(0, 0, 0); // radius unused
    this._scale = 1;
    this._panOffset = new THREE.Vector3();
    this._pointers = new Map();
    this._lastPinch = 0;
    this._lastMid = null;
    domElement.style.touchAction = 'none';
    var self = this;
    domElement.addEventListener('pointerdown', function (e) {
      if (!self.enabled) return;
      self._pointers.set(e.pointerId, { x: e.clientX, y: e.clientY, button: e.button, ctrl: e.ctrlKey });
      try { domElement.setPointerCapture(e.pointerId); } catch (err) {}
      if (self._pointers.size === 2) {
        var p = Array.from(self._pointers.values());
        self._lastPinch = Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y);
        self._lastMid = { x: (p[0].x + p[1].x) / 2, y: (p[0].y + p[1].y) / 2 };
      }
    });
    domElement.addEventListener('pointermove', function (e) {
      if (!self.enabled || !self._pointers.has(e.pointerId)) return;
      var prev = self._pointers.get(e.pointerId);
      var dx = e.clientX - prev.x, dy = e.clientY - prev.y;
      self._pointers.set(e.pointerId, { x: e.clientX, y: e.clientY, button: prev.button, ctrl: prev.ctrl });
      if (self._pointers.size === 1) {
        var pan = prev.button === 2 || prev.button === 1 || prev.ctrl;
        if (pan && self.enablePan) self._pan(dx, dy);
        else if (self.enableRotate) self._rotate(dx, dy);
      } else if (self._pointers.size === 2) {
        var p = Array.from(self._pointers.values());
        var dist = Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y);
        var mid = { x: (p[0].x + p[1].x) / 2, y: (p[0].y + p[1].y) / 2 };
        if (self.enableZoom && self._lastPinch > 0 && dist > 0) self._scale *= self._lastPinch / dist;
        if (self.enablePan && self._lastMid) self._pan(mid.x - self._lastMid.x, mid.y - self._lastMid.y);
        self._lastPinch = dist; self._lastMid = mid;
      }
    });
    function up(e) { self._pointers.delete(e.pointerId); self._lastPinch = 0; self._lastMid = null; }
    domElement.addEventListener('pointerup', up);
    domElement.addEventListener('pointercancel', up);
    domElement.addEventListener('wheel', function (e) {
      if (!self.enabled || !self.enableZoom) return;
      e.preventDefault();
      self._scale *= e.deltaY > 0 ? 1.1 : 0.9;
    }, { passive: false });
    domElement.addEventListener('contextmenu', function (e) { e.preventDefault(); });
  }
  OrbitControls.prototype._rotate = function (dx, dy) {
    var h = this.domElement.clientHeight || 1;
    this._sphDelta.theta -= 2 * Math.PI * dx / h;
    this._sphDelta.phi -= 2 * Math.PI * dy / h;
  };
  OrbitControls.prototype._pan = function (dx, dy) {
    var cam = this.camera;
    var dist = cam.position.distanceTo(this.target);
    var h = this.domElement.clientHeight || 1;
    var scale = 2 * dist * Math.tan((cam.fov / 2) * Math.PI / 180) / h;
    var xAxis = new THREE.Vector3().setFromMatrixColumn(cam.matrix, 0);
    var yAxis = new THREE.Vector3().setFromMatrixColumn(cam.matrix, 1);
    this._panOffset.addScaledVector(xAxis, -dx * scale).addScaledVector(yAxis, dy * scale);
  };
  OrbitControls.prototype.update = function () {
    var cam = this.camera;
    var offset = new THREE.Vector3().copy(cam.position).sub(this.target);
    var sph = new THREE.Spherical().setFromVector3(offset);
    if (this.autoRotate && this.enabled) this._sphDelta.theta -= 2 * Math.PI / 60 / 60 * this.autoRotateSpeed;
    sph.theta += this._sphDelta.theta;
    sph.phi += this._sphDelta.phi;
    sph.phi = Math.max(this.minPolarAngle, Math.min(this.maxPolarAngle, sph.phi));
    sph.radius = Math.max(this.minDistance, Math.min(this.maxDistance, sph.radius * this._scale));
    this.target.add(this._panOffset);
    offset.setFromSpherical(sph);
    cam.position.copy(this.target).add(offset);
    cam.lookAt(this.target);
    if (this.enableDamping) {
      this._sphDelta.theta *= (1 - this.dampingFactor);
      this._sphDelta.phi *= (1 - this.dampingFactor);
      this._panOffset.multiplyScalar(1 - this.dampingFactor);
    } else {
      this._sphDelta.theta = 0; this._sphDelta.phi = 0; this._panOffset.set(0, 0, 0);
    }
    this._scale = 1;
    return true;
  };
  THREE.OrbitControls = OrbitControls;
})();
