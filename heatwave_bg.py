"""Interactive WebGL2 Heatwave background integration for TaskWise."""

from __future__ import annotations

import json
import streamlit.components.v1 as components

HEATWAVE_CONFIG = {
    "colors": ["#1d2b6b", "#2f62c9", "#5fb0f0", "#c9ecff", "#ffffff"],
    "backgroundColor": "transparent",
    "source": "top",
    "spacing": 0.85,
    "spread": 1.5,
    "heat": 1,
    "speed": 0.6,
    "mouseInteraction": True,
    "clickWave": True,
    "tilt": 0,
    "stretch": 1,
    "sharpness": 1,
    "fill": 0.3,
    "haze": 0.25,
    "shimmer": 0,
    "grain": 0.25,
    "fade": 0,
    "opacity": 1,
    "intro": True,
    "mouseStrength": 1,
}


def render_heatwave_background() -> None:
    """Mount the WebGL2 Heatwave canvas behind the Streamlit UI via parent DOM."""
    config_json = json.dumps(HEATWAVE_CONFIG)
    html_snippet = f"""
    <!DOCTYPE html>
    <html>
    <head><meta charset="utf-8" /></head>
    <body style="margin:0;padding:0;background:transparent;">
    <script>
    (function() {{
      try {{
        var pWin = window.parent;
        var pDoc = pWin.document;

        // Collapse the helper iframe container so it takes zero layout space
        if (window.frameElement) {{
          var holder = window.frameElement.closest('[data-testid="stElementContainer"]') || window.frameElement.parentElement;
          if (holder) {{
            holder.style.height = '0px';
            holder.style.minHeight = '0px';
            holder.style.margin = '0px';
            holder.style.padding = '0px';
            holder.style.overflow = 'hidden';
          }}
        }}

        // Avoid re-initializing on Streamlit reruns / page switches
        if (pDoc.getElementById('taskwise-heatwave-bg')) {{
          return;
        }}

        var styleId = 'taskwise-heatwave-style';
        if (!pDoc.getElementById(styleId)) {{
          var styleEl = pDoc.createElement('style');
          styleEl.id = styleId;
          styleEl.textContent =
            '.heatwave-container {{ position: relative; width: 100%; height: 100%; overflow: hidden; }}' +
            '.heatwave-canvas {{ position: absolute; inset: 0; display: block; width: 100%; height: 100%; }}' +
            '#taskwise-heatwave-bg {{ position: fixed; inset: 0; width: 100vw; height: 100vh; z-index: 0; pointer-events: none; }}';
          pDoc.head.appendChild(styleEl);
        }}

        var container = pDoc.createElement('div');
        container.id = 'taskwise-heatwave-bg';
        container.className = 'heatwave-container';

        var canvas = pDoc.createElement('canvas');
        canvas.className = 'heatwave-canvas';
        canvas.setAttribute('aria-hidden', 'true');
        container.appendChild(canvas);

        pDoc.body.insertBefore(container, pDoc.body.firstChild);

        var cfg = {config_json};
        var MAX_COLORS = 8;
        var MAX_WAVES = 3;
        var MAX_RENDER_DIM = 2400;
        var INTRO_SECONDS = 3.4;
        var WAVE_SECONDS = 2.8;

        var VERTEX = '#version 300 es\\n' +
          'void main() {{\\n' +
          '  vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2));\\n' +
          '  gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0);\\n' +
          '}}';

        var FRAGMENT = '#version 300 es\\n' +
          'precision highp float;\\n' +
          'uniform vec2 uRes;\\n' +
          'uniform float uTime;\\n' +
          'uniform vec3 uColors[' + MAX_COLORS + '];\\n' +
          'uniform float uColorCount;\\n' +
          'uniform vec4 uBackground;\\n' +
          'uniform vec2 uOrigin;\\n' +
          'uniform float uScale;\\n' +
          'uniform float uAngle;\\n' +
          'uniform float uSpacing;\\n' +
          'uniform float uSpread;\\n' +
          'uniform float uStretch;\\n' +
          'uniform float uSharpness;\\n' +
          'uniform float uHeat;\\n' +
          'uniform float uFill;\\n' +
          'uniform float uHaze;\\n' +
          'uniform float uGrain;\\n' +
          'uniform float uSeed;\\n' +
          'uniform float uShimmer;\\n' +
          'uniform float uFlow;\\n' +
          'uniform vec4 uCursor;\\n' +
          'uniform vec2 uDrag;\\n' +
          'uniform vec2 uWaves[' + MAX_WAVES + '];\\n' +
          'uniform vec2 uIntro;\\n' +
          'uniform float uFade;\\n' +
          'uniform float uOpacity;\\n' +
          'out vec4 outColor;\\n' +
          'uint hashu(uint x) {{\\n' +
          '  x ^= x >> 16u; x *= 0x7feb352du;\\n' +
          '  x ^= x >> 15u; x *= 0x846ca68bu;\\n' +
          '  x ^= x >> 16u; return x;\\n' +
          '}}\\n' +
          'float hash12(vec2 p) {{\\n' +
          '  ivec2 c = ivec2(floor(p));\\n' +
          '  uint h = hashu(uint(c.x) * 0x9e3779b9u ^ hashu(uint(c.y) + 0x7f4a7c15u));\\n' +
          '  return float(h) / 4294967295.0;\\n' +
          '}}\\n' +
          'float speckle(vec2 p) {{\\n' +
          '  ivec2 c = ivec2(floor(p));\\n' +
          '  uint h = hashu(uint(c.x) * 0x9e3779b9u ^ hashu(uint(c.y) + 0x7f4a7c15u + uint(uSeed) * 0x632be5abu));\\n' +
          '  return float(h) / 4294967295.0;\\n' +
          '}}\\n' +
          'float noise(vec2 p) {{\\n' +
          '  vec2 i = floor(p);\\n' +
          '  vec2 f = fract(p);\\n' +
          '  f = f * f * (3.0 - 2.0 * f);\\n' +
          '  float a = hash12(i);\\n' +
          '  float b = hash12(i + vec2(1.0, 0.0));\\n' +
          '  float c = hash12(i + vec2(0.0, 1.0));\\n' +
          '  float d = hash12(i + vec2(1.0, 1.0));\\n' +
          '  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);\\n' +
          '}}\\n' +
          'vec4 ramp(float v) {{\\n' +
          '  float x = clamp(v, 0.0, 1.0) * uColorCount;\\n' +
          '  vec3 c = vec3(0.0);\\n' +
          '  float keep = 1.0;\\n' +
          '  for (int i = 0; i < ' + MAX_COLORS + '; i++) {{\\n' +
          '    if (float(i) >= uColorCount) break;\\n' +
          '    float w = smoothstep(float(i), float(i) + 1.0, x);\\n' +
          '    c = mix(c, uColors[i], w);\\n' +
          '    keep *= 1.0 - w;\\n' +
          '  }}\\n' +
          '  return vec4(c, 1.0 - keep);\\n' +
          '}}\\n' +
          'float feather(float x, float w) {{\\n' +
          '  if (w <= 0.0) return 1.0;\\n' +
          '  float t = clamp(min(x, 1.0 - x) / w, 0.0, 1.0);\\n' +
          '  return t * t * t * (t * (t * 6.0 - 15.0) + 10.0);\\n' +
          '}}\\n' +
          'void main() {{\\n' +
          '  vec2 R = max(uRes, vec2(1.0));\\n' +
          '  vec2 uv = gl_FragCoord.xy / R;\\n' +
          '  float t = uTime;\\n' +
          '  vec2 P = (uv - uOrigin) * vec2(R.x / R.y, 1.0) * uScale;\\n' +
          '  vec2 toCursor = P - uCursor.xy;\\n' +
          '  float spot = dot(toCursor, toCursor);\\n' +
          '  float near = exp(-spot / 0.035);\\n' +
          '  P -= toCursor * uCursor.w * near + uDrag * exp(-spot / 0.07);\\n' +
          '  if (uShimmer > 0.0) {{\\n' +
          '    vec2 drift = vec2(0.0, -uFlow);\\n' +
          '    float n1 = noise(P * vec2(6.0, 4.0) + drift) + 0.5 * noise(P * vec2(13.0, 9.0) + drift * 1.7 + 17.0);\\n' +
          '    float n2 = noise(P * vec2(5.0, 7.0) + drift * 1.3 + 31.0);\\n' +
          '    P += uShimmer * vec2(0.02 * (n1 - 0.75), 0.01 * (n2 - 0.5));\\n' +
          '  }}\\n' +
          '  float ca = cos(uAngle);\\n' +
          '  float sa = sin(uAngle);\\n' +
          '  P = vec2(ca * P.x - sa * P.y, sa * P.x + ca * P.y);\\n' +
          '  vec2 Q = P * vec2(uStretch, 1.0);\\n' +
          '  float r = length(Q);\\n' +
          '  float th = atan(Q.x, Q.y);\\n' +
          '  float rise = pow(max(r, 1e-4), 0.65) * 6.5;\\n' +
          '  float u = rise / uSpacing - t * 0.15;\\n' +
          '  float f = fract(u);\\n' +
          '  float sp = f < 0.6 ? 0.5 * f / 0.6 : 0.5 + 0.5 * (f - 0.6) / 0.4;\\n' +
          '  float ang = exp(-pow(abs(th) / (0.68 * uSpread), 2.4));\\n' +
          '  float wave = pow(sin(3.14159265 * sp), (1.6 + 2.6 * (1.0 - ang)) * uSharpness);\\n' +
          '  float amp = 0.55 + 0.10 * smoothstep(0.14, 0.28, r)\\n' +
          '                   + 0.10 * smoothstep(0.28, 0.43, r)\\n' +
          '                   + 0.13 * smoothstep(0.43, 0.63, r)\\n' +
          '                   + 0.12 * smoothstep(0.63, 0.85, r);\\n' +
          '  float core = smoothstep(0.02, 0.12, r);\\n' +
          '  amp *= core;\\n' +
          '  float floorv = uFill * smoothstep(0.45, 0.85, r);\\n' +
          '  float v = amp * ang * mix(wave, 1.0, floorv);\\n' +
          '  v += uHaze * exp(-pow(th / uSpread, 2.0)) * smoothstep(0.03, 0.3, r);\\n' +
          '  v *= uHeat;\\n' +
          '  for (int k = 0; k < ' + MAX_WAVES + '; k++) {{\\n' +
          '    vec2 pulse = uWaves[k];\\n' +
          '    if (pulse.y <= 0.0) continue;\\n' +
          '    float band = rise - pulse.x;\\n' +
          '    v += pulse.y * exp(-band * band / 0.2) * ang * core * mix(0.35, 1.0, wave);\\n' +
          '  }}\\n' +
          '  v *= 1.0 + uCursor.z * near;\\n' +
          '  v += uCursor.z * near * 0.05 * ang;\\n' +
          '  v *= 1.0 - smoothstep(uIntro.x - 1.1, uIntro.x, rise);\\n' +
          '  v += uIntro.y * exp(-pow((rise - uIntro.x + 0.45) / 0.4, 2.0)) * ang * core * mix(0.3, 1.0, wave) * 0.5;\\n' +
          '  vec4 ink = ramp(v);\\n' +
          '  ink *= feather(uv.x, uFade * 0.34) * feather(uv.y, uFade * 0.44);\\n' +
          '  float speck = (speckle(gl_FragCoord.xy) - 0.5) * uGrain + (hash12(gl_FragCoord.xy) - 0.5) / 255.0;\\n' +
          '  if (uBackground.a > 0.5) {{\\n' +
          '    vec3 col = ink.rgb + uBackground.rgb * (1.0 - ink.a) + speck;\\n' +
          '    outColor = vec4(clamp(col, 0.0, 1.0), 1.0) * uOpacity;\\n' +
          '    return;\\n' +
          '  }}\\n' +
          '  vec3 col = ink.rgb + speck * ink.a;\\n' +
          '  outColor = vec4(clamp(col, 0.0, ink.a), ink.a) * uOpacity;\\n' +
          '}}';

        var UNIFORMS = [
          'uRes','uTime','uColors','uColorCount','uBackground','uOrigin','uScale','uAngle',
          'uSpacing','uSpread','uStretch','uSharpness','uHeat','uFill','uHaze','uGrain',
          'uSeed','uShimmer','uFlow','uCursor','uDrag','uWaves','uIntro','uFade','uOpacity'
        ];

        function clamp(v, min, max) {{ return Math.min(max, Math.max(min, v)); }}

        function compileShader(gl, type, source) {{
          var shader = gl.createShader(type);
          if (!shader) return null;
          gl.shaderSource(shader, source);
          gl.compileShader(shader);
          if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS) && !gl.isContextLost()) {{
            console.error(gl.getShaderInfoLog(shader));
          }}
          return shader;
        }}

        function createProgram(gl) {{
          var vertex = compileShader(gl, gl.VERTEX_SHADER, VERTEX);
          var fragment = compileShader(gl, gl.FRAGMENT_SHADER, FRAGMENT);
          var program = vertex && fragment ? gl.createProgram() : null;
          if (!vertex || !fragment || !program) {{
            if (vertex) gl.deleteShader(vertex);
            if (fragment) gl.deleteShader(fragment);
            return null;
          }}
          gl.attachShader(program, vertex);
          gl.attachShader(program, fragment);
          gl.linkProgram(program);
          gl.deleteShader(vertex);
          gl.deleteShader(fragment);
          if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {{
            if (!gl.isContextLost()) console.error(gl.getProgramInfoLog(program));
            gl.deleteProgram(program);
            return null;
          }}
          var uniforms = {{}};
          for (var i = 0; i < UNIFORMS.length; i++) {{
            uniforms[UNIFORMS[i]] = gl.getUniformLocation(program, UNIFORMS[i]);
          }}
          return {{ program: program, uniforms: uniforms }};
        }}

        function placeSource(source, aspect) {{
          if (source === 'top') return {{ x: 0.5, y: 0.92, angle: Math.PI, scale: 1 }};
          if (source === 'left') return {{ x: 0.08, y: 0.5, angle: Math.PI / 2, scale: 1 / aspect }};
          if (source === 'right') return {{ x: 0.92, y: 0.5, angle: -Math.PI / 2, scale: 1 / aspect }};
          if (source === 'center') return {{ x: 0.5, y: 0.5, angle: 0, scale: 1.84 }};
          return {{ x: 0.5, y: 0.08, angle: 0, scale: 1 }};
        }}

        var gl = canvas.getContext('webgl2', {{
          alpha: true,
          premultipliedAlpha: true,
          antialias: false,
          depth: false,
          stencil: false,
          powerPreference: 'default'
        }});
        if (!gl) return;
        var scene = createProgram(gl);
        if (!scene) return;

        var vao = gl.createVertexArray();
        var probe = pDoc.createElement('canvas');
        probe.width = 1;
        probe.height = 1;
        var probeContext = probe.getContext('2d', {{ willReadFrequently: true }});
        var reduce = pWin.matchMedia && pWin.matchMedia('(prefers-reduced-motion: reduce)').matches;
        var colorData = new Float32Array(MAX_COLORS * 3);
        var waveData = new Float32Array(MAX_WAVES * 2);
        var background = [0, 0, 0, 0];

        function toRgba(value) {{
          if (!probeContext || !value) return [0, 0, 0, 0];
          var css = /^[0-9a-f]{{3,8}}$/i.test(value) ? '#' + value : value;
          probeContext.clearRect(0, 0, 1, 1);
          probeContext.fillStyle = 'rgba(0, 0, 0, 0)';
          probeContext.fillStyle = css;
          probeContext.fillRect(0, 0, 1, 1);
          var d = probeContext.getImageData(0, 0, 1, 1).data;
          return [d[0] / 255, d[1] / 255, d[2] / 255, d[3] / 255];
        }}

        colorData.fill(0);
        cfg.colors.forEach(function(color, index) {{
          colorData.set(toRgba(color).slice(0, 3), index * 3);
        }});
        var bgRgba = toRgba(cfg.backgroundColor);
        background[0] = bgRgba[0];
        background[1] = bgRgba[1];
        background[2] = bgRgba[2];
        background[3] = bgRgba[3] > 0.5 ? 1 : 0;

        var state = {{
          time: 0,
          flow: 0,
          clock: 0,
          frame: 0,
          surge: 0,
          intro: cfg.intro && !reduce ? 0 : INTRO_SECONDS + 1,
          width: 1,
          height: 1,
          colorCount: cfg.colors.length,
          pointer: {{ x: 0, y: 0, inside: false, placed: false }},
          cursor: {{ x: 0.5, y: 0.5, glow: 0, energy: 0 }},
          trail: {{ x: 0.5, y: 0.5 }},
          drag: {{ x: 0, y: 0 }},
          waves: []
        }};

        var raf = 0;
        var last = 0;
        var lost = false;

        function render() {{
          if (lost) return;
          var w = canvas.width;
          var h = canvas.height;
          var aspect = state.width / Math.max(state.height, 1);
          var place = placeSource(cfg.source, aspect);
          var u = scene.uniforms;
          gl.bindFramebuffer(gl.FRAMEBUFFER, null);
          gl.viewport(0, 0, w, h);
          gl.disable(gl.BLEND);
          gl.useProgram(scene.program);
          gl.bindVertexArray(vao);
          gl.uniform2f(u.uRes, w, h);
          gl.uniform1f(u.uTime, state.time);
          gl.uniform3fv(u.uColors, colorData);
          gl.uniform1f(u.uColorCount, state.colorCount);
          gl.uniform4f(u.uBackground, background[0], background[1], background[2], background[3]);
          gl.uniform2f(u.uOrigin, place.x, place.y);
          gl.uniform1f(u.uScale, place.scale);
          gl.uniform1f(u.uAngle, place.angle + (cfg.tilt * Math.PI) / 180);
          gl.uniform1f(u.uSpacing, cfg.spacing);
          gl.uniform1f(u.uSpread, cfg.spread);
          gl.uniform1f(u.uStretch, 0.68 / cfg.stretch);
          gl.uniform1f(u.uSharpness, cfg.sharpness);
          gl.uniform1f(u.uHeat, cfg.heat);
          gl.uniform1f(u.uFill, cfg.fill);
          gl.uniform1f(u.uHaze, cfg.haze * 0.1);
          gl.uniform1f(u.uGrain, cfg.grain);
          gl.uniform1f(u.uSeed, state.frame);
          gl.uniform1f(u.uShimmer, cfg.shimmer);
          gl.uniform1f(u.uFlow, state.flow);

          var cursor = state.cursor;
          var lens = cursor.glow * Math.min(0.3, 0.1 * cfg.mouseStrength);
          var warmth = cursor.glow * cfg.mouseStrength * (0.28 + 0.5 * cursor.energy);
          gl.uniform4f(
            u.uCursor,
            (cursor.x - place.x) * aspect * place.scale,
            (cursor.y - place.y) * place.scale,
            warmth,
            lens
          );
          gl.uniform2f(u.uDrag, state.drag.x * aspect * place.scale, state.drag.y * place.scale);

          waveData.fill(0);
          state.waves.forEach(function(pulse, index) {{
            var age = state.clock - pulse.start;
            var life = clamp(1 - age / WAVE_SECONDS, 0, 1);
            waveData[index * 2] = -0.4 + age * 3.8;
            waveData[index * 2 + 1] = 0.7 * Math.pow(life, 1.6) * pulse.strength;
          }});
          gl.uniform2fv(u.uWaves, waveData);

          var rampVal = clamp(state.intro / INTRO_SECONDS, 0, 1);
          var eased = 1 - (1 - rampVal) * (1 - rampVal);
          gl.uniform2f(u.uIntro, rampVal >= 1 ? 1000 : -0.6 + eased * 10.6, rampVal >= 1 ? 0 : 1 - eased);
          gl.uniform1f(u.uFade, cfg.fade);
          gl.uniform1f(u.uOpacity, cfg.opacity);
          gl.drawArrays(gl.TRIANGLES, 0, 3);
          gl.bindVertexArray(null);
        }}

        function resize() {{
          var width = Math.max(1, container.clientWidth);
          var height = Math.max(1, container.clientHeight);
          var base = Math.min(pWin.devicePixelRatio || 1, 2);
          var longest = Math.max(width, height) * base;
          var ratio = longest > MAX_RENDER_DIM ? (base * MAX_RENDER_DIM) / longest : base;
          var pixelWidth = Math.max(1, Math.round(width * ratio));
          var pixelHeight = Math.max(1, Math.round(height * ratio));
          if (canvas.width !== pixelWidth || canvas.height !== pixelHeight) {{
            canvas.width = pixelWidth;
            canvas.height = pixelHeight;
          }}
          state.width = width;
          state.height = height;
          render();
        }}

        function frame(now) {{
          raf = 0;
          if (pDoc.hidden || lost) return;
          var dt = last ? Math.min(0.05, (now - last) / 1000) : 0;
          last = now;
          var moving = !reduce;
          var pointer = state.pointer;
          var cursor = state.cursor;
          var trail = state.trail;
          var drag = state.drag;

          if (moving) {{
            state.clock += dt;
            state.frame = (state.frame + 1) % 4096;
            state.intro += dt;
            state.surge *= Math.exp(-dt / 0.6);
            state.time += dt * cfg.speed * (1 + state.surge * 2.5);
            state.flow += dt * (0.7 + Math.abs(cfg.speed) * 0.3);
            state.waves = state.waves.filter(function(pulse) {{ return state.clock - pulse.start < WAVE_SECONDS; }});
          }} else if (state.intro < INTRO_SECONDS) {{
            state.intro = INTRO_SECONDS + 1;
          }}

          var active = cfg.mouseInteraction && pointer.inside && !reduce;
          var glowGoal = active ? 1 : 0;
          if (dt > 0) {{
            if (active) {{
              var px = pointer.x / state.width;
              var py = 1 - pointer.y / state.height;
              var follow = 1 - Math.exp(-dt / 0.06);
              var stepX = (px - cursor.x) * follow;
              var stepY = (py - cursor.y) * follow;
              cursor.x += stepX;
              cursor.y += stepY;
              var aspect = state.width / Math.max(state.height, 1);
              var pace = Math.hypot(stepX * aspect, stepY) / dt;
              cursor.energy += (Math.min(1, pace * 0.8) - cursor.energy) * (1 - Math.exp(-dt / 0.25));
            }} else {{
              cursor.energy *= Math.exp(-dt / 0.4);
            }}
            var lag = 1 - Math.exp(-dt / 0.22);
            trail.x += (cursor.x - trail.x) * lag;
            trail.y += (cursor.y - trail.y) * lag;
            var limit = 0.035 * Math.min(cfg.mouseStrength, 2) * cursor.glow;
            var aspect2 = state.width / Math.max(state.height, 1);
            var pullX = (cursor.x - trail.x) * 0.7;
            var pullY = (cursor.y - trail.y) * 0.7;
            var pull = Math.hypot(pullX * aspect2, pullY);
            var scale = pull > limit ? limit / pull : 1;
            drag.x = pullX * scale;
            drag.y = pullY * scale;
            cursor.glow += (glowGoal - cursor.glow) * (1 - Math.exp(-dt / (active ? 0.3 : 0.55)));
          }}

          render();
          var settling =
            Math.hypot(cursor.x - trail.x, cursor.y - trail.y) > 0.0005 ||
            cursor.energy > 0.002 ||
            Math.abs(glowGoal - cursor.glow) > 0.002;
          if (moving || settling) raf = pWin.requestAnimationFrame(frame);
          else last = 0;
        }}

        function wake() {{
          if (!raf && !pDoc.hidden && !lost) raf = pWin.requestAnimationFrame(frame);
        }}

        function locate(event) {{
          var rect = container.getBoundingClientRect();
          var x = event.clientX - rect.left;
          var y = event.clientY - rect.top;
          return {{ x: x, y: y, inside: x >= 0 && y >= 0 && x <= rect.width && y <= rect.height }};
        }}

        pWin.addEventListener('pointermove', function(event) {{
          var spot = locate(event);
          var pointer = state.pointer;
          var cursor = state.cursor;
          var trail = state.trail;
          if (spot.inside && !pointer.placed && cursor.glow < 0.05) {{
            cursor.x = spot.x / Math.max(state.width, 1);
            cursor.y = 1 - spot.y / Math.max(state.height, 1);
            trail.x = cursor.x;
            trail.y = cursor.y;
          }}
          pointer.x = spot.x;
          pointer.y = spot.y;
          pointer.inside = spot.inside;
          pointer.placed = spot.inside;
          wake();
        }}, {{ passive: true }});

        pWin.addEventListener('pointerdown', function(event) {{
          if (!cfg.mouseInteraction || !cfg.clickWave || event.button !== 0 || reduce) return;
          if (event.target instanceof pWin.Element &&
              event.target.closest('a, button, input, textarea, select, label, [role="button"]')) {{
            return;
          }}
          var spot = locate(event);
          if (!spot.inside) return;
          state.surge = Math.min(1.5, state.surge + 1);
          state.waves.push({{ start: state.clock, strength: Math.min(1.5, 0.5 + 0.5 * cfg.mouseStrength) }});
          while (state.waves.length > MAX_WAVES) state.waves.shift();
          wake();
        }});

        pDoc.documentElement.addEventListener('pointerleave', function() {{
          state.pointer.inside = false;
          state.pointer.placed = false;
          wake();
        }});

        pDoc.addEventListener('visibilitychange', function() {{
          last = 0;
          wake();
        }});

        pWin.addEventListener('resize', resize);
        if (pWin.ResizeObserver) {{
          new pWin.ResizeObserver(resize).observe(container);
        }}

        canvas.addEventListener('webglcontextlost', function(e) {{
          e.preventDefault();
          lost = true;
          pWin.cancelAnimationFrame(raf);
          raf = 0;
        }});

        resize();
        wake();
      }} catch (err) {{
        console.warn('TaskWise Heatwave background skipped:', err);
      }}
    }})();
    </script>
    </body>
    </html>
    """
    components.html(html_snippet, height=0, scrolling=False)
