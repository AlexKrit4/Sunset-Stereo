const motion = matchMedia('(prefers-reduced-motion: reduce)');
const canvas = document.createElement('canvas');
canvas.className = 'beach-motion';
canvas.setAttribute('aria-hidden', 'true');

const vertex = `
attribute vec2 position;
varying vec2 screenUV;
void main() {
  gl_Position = vec4(position, 0.0, 1.0);
  screenUV = position * vec2(.5, -.5) + .5;
}`;

const fragment = `
precision highp float;
uniform sampler2D beach;
uniform vec2 cover;
uniform float time;
varying vec2 screenUV;

float region(vec2 p, vec2 center, vec2 radius) {
  return 1.0 - smoothstep(.38, 1.0, length((p - center) / radius));
}

void main() {
  vec2 uv = (screenUV - .5) * cover + .5;
  vec2 offset = vec2(0.0);

  float west = region(uv, vec2(.215,.19), vec2(.16,.25));
  float east = region(uv, vec2(.803,.20), vec2(.16,.26));
  float bend = smoothstep(.045,.35,uv.y);
  offset.x += bend * (.0060 * west * sin(time * 1.08) + .0067 * east * sin(time * .88));
  offset.y += bend * (.0026 * west * sin(time * 1.08) - .0029 * east * sin(time * .88));

  float cloudsA = region(uv, vec2(.365,.253), vec2(.17,.083));
  float cloudsB = region(uv, vec2(.643,.233), vec2(.19,.077));
  float cloudsC = region(uv, vec2(.746,.441), vec2(.12,.095));
  float cloudsD = region(uv, vec2(.268,.426), vec2(.12,.088));
  offset.x += .012 * cloudsA * sin(time * .22) + .014 * cloudsB * sin(time * .17);
  offset.x += .009 * cloudsC * sin(time * .19) + .009 * cloudsD * sin(time * .23);

  float sea = smoothstep(.610,.655,uv.y) * (1.0 - smoothstep(.797,.828,uv.y));
  sea *= smoothstep(.115,.245,uv.x) * (1.0 - smoothstep(.764,.908,uv.x));
  float surf = sin(uv.y * 129.0 - time * 2.15 + sin(uv.x * 14.0) * .72);
  float swell = sin(uv.x * 38.0 + uv.y * 37.0 - time * 1.75);
  offset += sea * vec2(.0048 * swell, .0044 * surf + .0018 * swell);

  vec3 color = texture2D(beach, uv + offset).rgb;
  float foam = smoothstep(.35,.68,max(color.r, max(color.g,color.b)));
  color *= 1.0 + sea * foam * .06 * surf;
  gl_FragColor = vec4(color, 1.0);
}`;

let gl;
let frame = 0;
function run(image) {
  gl = canvas.getContext('webgl', { alpha: false, antialias: false, depth: false });
  if (!gl) return;

  function compile(type, source) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw new Error('Beach shader did not compile');
    return shader;
  }

  const program = gl.createProgram();
  gl.attachShader(program, compile(gl.VERTEX_SHADER, vertex));
  gl.attachShader(program, compile(gl.FRAGMENT_SHADER, fragment));
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return;
  gl.useProgram(program);
  const cover = gl.getUniformLocation(program, 'cover');
  const time = gl.getUniformLocation(program, 'time');
  const positions = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, positions);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1,-1, 1,-1, -1,1, 1,1]), gl.STATIC_DRAW);
  const position = gl.getAttribLocation(program, 'position');
  gl.enableVertexAttribArray(position);
  gl.vertexAttribPointer(position, 2, gl.FLOAT, false, 0, 0);

  const texture = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, texture);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, image);
  if (gl.getError() !== gl.NO_ERROR) return;
  document.body.prepend(canvas);

  let last = 0;
  let elapsed = 0;
  let width = 0;
  let height = 0;
  function draw(now) {
    frame = 0;
    if (motion.matches || document.hidden || gl.isContextLost()) return;
    if (!last || now - last >= 32) {
      if (last) elapsed += Math.min(now - last, 64) / 1000;
      last = now;
      if (width !== canvas.clientWidth || height !== canvas.clientHeight) {
        width = canvas.clientWidth;
        height = canvas.clientHeight;
        if (!width || !height) return;
        const scale = Math.min(1, 1920 / width, 1200 / height);
        canvas.width = Math.round(width * scale);
        canvas.height = Math.round(height * scale);
        gl.viewport(0, 0, canvas.width, canvas.height);
        const fit = Math.max(width / image.naturalWidth, height / image.naturalHeight);
        gl.uniform2f(cover, width / (image.naturalWidth * fit), height / (image.naturalHeight * fit));
      }
      gl.uniform1f(time, elapsed);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    }
    frame = requestAnimationFrame(draw);
  }

  function resume() {
    if (!frame && !motion.matches && !document.hidden) {
      last = 0;
      width = 0;
      frame = requestAnimationFrame(draw);
    }
  }

  motion.addEventListener('change', resume);
  document.addEventListener('visibilitychange', resume);
  canvas.addEventListener('webglcontextlost', () => {
    cancelAnimationFrame(frame);
    frame = 0;
    canvas.remove();
  }, { once: true });
  resume();
}

let requested = false;
async function mount() {
  if (requested || motion.matches) return;
  requested = true;
  try {
    const image = new Image();
    image.src = new URL('./beach-scene6.jpg', import.meta.url).href;
    await image.decode();
    run(image);
  } catch {
    canvas.remove();
  }
}

motion.addEventListener('change', mount);
mount();
