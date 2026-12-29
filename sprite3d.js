/* ===== 精灵帧角色：一个姿势一张画，按招式切帧 =====
   帧与帧之间靠位移、倾身、挤压拉伸、残影把动作接起来——机战的老办法。
   攻击是三拍连播：起手 aw → 挥击 atk → 收势 af，每拍各有自己的根位移。 */

const SPMAP = { idle:'idle', windup:'aw', cast:'cst', slash:'atk', point:'atk',
                guard:'grd', hit:'grd', dodge:'ddg', fly:'cst', victory:'af' };
/* 每个姿势的二次运动：根位移(米) / 倾角 / 挤压 / 切帧时的放大冲击 */
const SPMOT = {
  idle   :{ x:0.00, y:0.00, rz: 0.00, sq:0.00, pop:0.00, spd:3.0 },
  windup :{ x:-0.26, y:0.01, rz: 0.07, sq:0.05, pop:0.06, spd:9.0 },
  cast   :{ x:0.06, y:0.09, rz:-0.02, sq:-0.05, pop:0.10, spd:6.0 },
  slash  :{ x:0.58, y:0.00, rz:-0.09, sq:0.06, pop:0.15, spd:16.0 },
  point  :{ x:0.16, y:0.00, rz:-0.03, sq:0.02, pop:0.08, spd:9.0 },
  guard  :{ x:-0.13, y:-0.03, rz: 0.02, sq:0.07, pop:0.09, spd:11.0 },
  hit    :{ x:-0.34, y:0.00, rz: 0.13, sq:0.09, pop:0.17, spd:18.0 },
  dodge  :{ x:-0.28, y:0.05, rz: 0.16, sq:-0.04, pop:0.12, spd:15.0 },
  fly    :{ x:0.22, y:0.38, rz:-0.06, sq:-0.08, pop:0.10, spd:7.0 },
  victory:{ x:0.00, y:0.06, rz: 0.00, sq:-0.03, pop:0.06, spd:5.0 },
  /* 挥击三拍各自的运动目标 */
  _aw    :{ x:-0.30, y:0.02, rz: 0.09, sq:0.06, pop:0.07, spd:13.0, gh:0 },
  _atk   :{ x: 0.62, y:0.00, rz:-0.10, sq:0.07, pop:0.20, spd:30.0, gh:1 },
  _af    :{ x: 0.46, y:0.00, rz:-0.15, sq:-0.04, pop:0.05, spd:11.0, gh:1 },
  _pk    :{ x: 0.30, y:0.00, rz:-0.05, sq:0.03, pop:0.12, spd:20.0, gh:1 },
  _pf    :{ x: 0.20, y:0.00, rz:-0.08, sq:-0.02, pop:0.04, spd:9.0, gh:0 }
};
/* 招式帧序：{f:帧名, t:这一拍的秒数, m:运动键}。缺的帧会自动跳过。 */
const SPSEQ = {
  slash  : [ {f:'aw', t:0.105, m:'_aw'}, {f:'atk', t:0.080, m:'_atk'}, {f:'af', t:0.230, m:'_af'} ],
  point  : [ {f:'atk',t:0.090, m:'_pk'}, {f:'af',  t:0.170, m:'_pf'} ],
  victory: [ {f:'af', t:0.420, m:'victory'}, {f:'idle', t:9.0, m:'idle'} ]
};

function spriteFigure(THREE, frames, meta){
  const MT  = meta || {};
  const BH  = MT.bh || 0.92, FY = MT.fy || 0.98, AR = MT.ar || 0.9;
  const BODY = 1.62;                       /* 角色在镜头里的身高（米）——留出顶部对话条的位置 */
  const PH  = BODY / BH;                   /* 整张画在世界里的高度 */
  const PW  = PH * AR;
  const g = new THREE.Group();
  /* 画面原点挪到脚底线：画顶在 +PH*FY，画底在 -PH*(1-FY) */
  const geo = new THREE.PlaneGeometry(1, 1, 1, 1);
  geo.translate(0, FY - 0.5, 0);
  const mat = new THREE.MeshBasicMaterial({ transparent:true, alphaTest:0.06,
    side:THREE.DoubleSide, depthWrite:false });
  if (mat.toneMapped !== undefined) mat.toneMapped = false;
  mat.userData.baseC = new THREE.Color(0xffffff);
  const mesh = new THREE.Mesh(geo, mat);
  mesh.renderOrder = 4; g.add(mesh);

  /* 残影：出招时在身后留三层淡影 */
  const GH = [];
  for (let i = 0; i < 3; i++){
    const m2 = new THREE.MeshBasicMaterial({ transparent:true, opacity:0, depthWrite:false,
      side:THREE.DoubleSide, blending:THREE.AdditiveBlending });
    if (m2.toneMapped !== undefined) m2.toneMapped = false;
    const gh = new THREE.Mesh(geo, m2); gh.renderOrder = 3; gh.visible = false; g.add(gh); GH.push(gh);
  }
  let sh = null;
  try{
    sh = new THREE.Sprite(new THREE.SpriteMaterial({ map: blobTex(), color:0x0d1018,
      transparent:true, opacity:0.40, depthWrite:false, depthTest:false }));
    sh.position.set(0, 0.02, -0.02); g.add(sh);
  }catch(e){}

  const TEX = {}, L = new THREE.TextureLoader();
  for (const k in frames){
    if (!frames[k]) continue;
    const t = L.load(frames[k]);
    if (t.colorSpace !== undefined && THREE.SRGBColorSpace) t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 4; TEX[k] = t;
  }
  const first = TEX.idle ? 'idle' : Object.keys(TEX)[0];
  mat.map = TEX[first]; mat.needsUpdate = true;

  g.userData = { kind:'sprite', mesh, mat, H:BODY, PH, PW, TEX, GH, shadow:sh,
    scale:1, root:g, face:1, frame:first, pose:'idle', pt:0, ft:0, pop:0, seq:null, si:-1,
    off:{x:0,y:0}, rz:0, sq:0, flash:0,
    s:{ lean:0, crouch:0, push:0, shake:0, rise:0 }, motion:{x:0,y:0} };
  return g;
}

function animSprite(m, pose, t, dt, flip){
  const u = m.userData; if (!u || u.kind !== 'sprite') return;
  const d = Math.min(0.05, dt || 0.016);
  if (u.pose !== pose){
    u.pose = pose; u.pt = 0;
    /* 取这个招式的帧序，缺帧的直接剔掉；一帧都不剩就退回单帧 */
    const raw = SPSEQ[pose];
    u.seq = raw ? raw.filter(st => u.TEX[st.f]) : null;
    if (u.seq && !u.seq.length) u.seq = null;
    u.si = -1;
  }
  u.pt += d;

  /* 当前该放第几拍。一次只前进一拍——哪怕掉帧掉得厉害，
     每一拍也至少画得出一帧，挥击不会被整个跳过去。 */
  let want = SPMAP[pose] || 'idle', mk = pose, si = -1;
  if (u.seq){
    if (u.si < 0){ si = 0; u.ft = 0; }
    else { si = u.si;
      if (u.ft >= u.seq[si].t && si < u.seq.length - 1) si++; }
    want = u.seq[si].f; mk = u.seq[si].m || pose;
  }
  const fr = u.TEX[want] ? want : (u.TEX.atk && (want === 'aw' || want === 'af') ? 'atk'
                                 : (u.TEX.idle ? 'idle' : u.frame));
  const M = SPMOT[mk] || SPMOT[pose] || SPMOT.idle;
  if (fr !== u.frame || si !== u.si){        /* 切帧：给一次放大冲击 */
    u.frame = fr; u.mat.map = u.TEX[fr]; u.mat.needsUpdate = true;
    u.pop = Math.max(u.pop, M.pop || 0); u.ft = 0; u.si = si;
  }
  u.ft = (u.ft || 0) + d;

  const k = 1 - Math.pow(0.0001, d * (M.spd / 6));
  u.off.x += (M.x - u.off.x) * k;
  u.off.y += (M.y - u.off.y) * k;
  u.rz    += (M.rz - u.rz) * k;
  u.sq    += (M.sq - u.sq) * k;
  u.pop   *= Math.pow(0.0025, d);

  const br = Math.sin(t * 1.9) * 0.010;      /* 待机呼吸 */
  const f  = flip || 1;
  const sx = u.PW * (1 + u.sq * 0.5 + u.pop * 0.5) * f;
  const sy = u.PH * (1 - u.sq + br + u.pop * 0.7);
  u.mesh.scale.set(sx, sy, 1);
  const shk = u.s.shake ? (Math.random() - 0.5) * u.s.shake : 0;
  u.mesh.rotation.z = u.rz * f + shk * 0.12;
  u.root.userData.motion = { x: u.off.x + shk * 0.06, y: u.off.y };
  if (u.shadow){
    u.shadow.scale.set(u.PW * 0.74 * (1 - u.off.y * 0.5), u.PW * 0.20, 1);
    u.shadow.material.opacity = 0.40 * Math.max(0.18, 1 - u.off.y * 1.2);
  }

  /* 残影：快动作时沿运动方向拖三层。帧序里只有标了 gh 的那几拍才拖。 */
  const span = u.seq ? 0.20 : 0.42;
  const lt   = u.seq ? u.ft : u.pt;
  const fast = (M.gh !== undefined ? M.gh > 0 : M.spd > 10) && lt < span;
  for (let i = 0; i < u.GH.length; i++){
    const gh = u.GH[i];
    const a = fast ? (0.30 - i * 0.09) * Math.max(0, 1 - lt / span) : 0;
    if (a > 0.005){
      gh.material.opacity = a;
      gh.material.map = u.mat.map; gh.material.needsUpdate = true;
      gh.scale.copy(u.mesh.scale);
      gh.rotation.z = u.mesh.rotation.z * (1 - (i + 1) * 0.18);
      gh.position.set(-M.x * (i + 1) * 0.11 * f, -M.y * (i + 1) * 0.06, -0.012 * (i + 1));
      gh.visible = true;
    } else { gh.material.opacity = 0; gh.visible = false; }
  }
}
