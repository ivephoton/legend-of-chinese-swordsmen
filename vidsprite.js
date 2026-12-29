/* ===== 视频动作条角色 =====
   每个动作是一张横条，N 帧并排。播放时只挪 UV，不换贴图。
   五个动作共用一张画布和一条脚底线，所以切动作人不跳、不变大小。 */

/* 招式 -> 用哪一条。windup 和 slash 同属 atk，换姿势时不重头播，
   不然起手刚抬到一半又跳回第一帧。 */
const VCLIP = { idle:'idle', windup:'atk', slash:'atk', point:'atk',
                cast:'cst',  fly:'cst',   guard:'grd', hit:'grd',
                dodge:'ddg', victory:'idle' };
/* 每条播多久（秒）、播完是停在最后一帧还是循环 */
const VPLAY = { idle:{d:0.86,loop:true}, atk:{d:0.46,loop:false},
                cst:{d:0.60,loop:true},  grd:{d:0.34,loop:false},
                ddg:{d:0.38,loop:false} };
/* 二次运动沿用机战那套：根位移、倾身、挤压、切帧冲击 */
const VMOT = {
  idle   :{ x:0.00, y:0.00, rz: 0.00, sq:0.00, pop:0.00, spd:3.0 },
  windup :{ x:-0.22, y:0.01, rz: 0.06, sq:0.04, pop:0.04, spd:9.0 },
  cast   :{ x:0.06, y:0.08, rz:-0.02, sq:-0.05, pop:0.06, spd:6.0 },
  slash  :{ x:0.54, y:0.00, rz:-0.08, sq:0.05, pop:0.10, spd:20.0, gh:1 },
  point  :{ x:0.22, y:0.00, rz:-0.04, sq:0.02, pop:0.07, spd:12.0, gh:1 },
  guard  :{ x:-0.13, y:-0.03, rz: 0.02, sq:0.06, pop:0.07, spd:11.0 },
  hit    :{ x:-0.34, y:0.00, rz: 0.13, sq:0.09, pop:0.15, spd:18.0 },
  dodge  :{ x:-0.30, y:0.05, rz: 0.15, sq:-0.04, pop:0.09, spd:16.0, gh:1 },
  fly    :{ x:0.22, y:0.36, rz:-0.06, sq:-0.08, pop:0.08, spd:7.0 },
  victory:{ x:0.00, y:0.06, rz: 0.00, sq:-0.03, pop:0.05, spd:5.0 }
};

function vidFigure(THREE, strips, meta){
  const MT = meta || {}, BH = MT.bh || 0.95, FY = MT.fy || 0.99, AR = MT.ar || 0.8;
  const NF = MT.n || {};
  const BODY = 1.62;                       /* 角色在镜头里的身高（米） */
  const PH = BODY / BH, PW = PH * AR;

  const COLS = MT.cols || 9, ROWS = MT.rows || 5;
  const ORDER = ['idle','atk','cst','grd','ddg'];
  const ROW = {}; ORDER.forEach((a,i)=>ROW[a]=i);
  const L = new THREE.TextureLoader();
  const TEX = L.load(typeof strips === 'string' ? strips : strips.sheet);
  TEX.wrapS = TEX.wrapT = THREE.ClampToEdgeWrapping;
  TEX.minFilter = THREE.LinearFilter; TEX.magFilter = THREE.LinearFilter;
  TEX.generateMipmaps = false;
  TEX.repeat.set(1 / COLS, 1 / ROWS);
  TEX.offset.set(0, 1 - 1 / ROWS);
  const first = 'idle';

  const geo = new THREE.PlaneGeometry(1, 1, 1, 1);
  geo.translate(0, FY - 0.5, 0);           /* 画面原点落在脚底线 */
  const mat = new THREE.MeshBasicMaterial({ map:TEX, transparent:true,
    alphaTest:0.03, depthWrite:false, side:THREE.DoubleSide, toneMapped:false });
  mat.userData.baseC = new THREE.Color(0xffffff);
  const mesh = new THREE.Mesh(geo, mat);

  const g = new THREE.Group(); g.add(mesh);

  /* 快动作时身后拖的三层加色残影 */
  const GH = [];
  for (let i = 0; i < 3; i++){
    const gm = new THREE.MeshBasicMaterial({ map:TEX, transparent:true,
      opacity:0, depthWrite:false, blending:THREE.AdditiveBlending,
      side:THREE.DoubleSide, toneMapped:false });
    const m = new THREE.Mesh(geo, gm); m.visible = false; mesh.add(m); GH.push(m);
  }
  /* 脚下的圆影 */
  let shadow = null;
  try{
    const cv = document.createElement('canvas'); cv.width = cv.height = 64;
    const c2 = cv.getContext('2d');
    const rg = c2.createRadialGradient(32,32,2,32,32,31);
    rg.addColorStop(0,'rgba(0,0,0,.55)'); rg.addColorStop(1,'rgba(0,0,0,0)');
    c2.fillStyle = rg; c2.fillRect(0,0,64,64);
    const st = new THREE.CanvasTexture(cv);
    shadow = new THREE.Mesh(new THREE.PlaneGeometry(1,1),
      new THREE.MeshBasicMaterial({ map:st, transparent:true, opacity:0.4,
        depthWrite:false, toneMapped:false }));
    shadow.rotation.x = -Math.PI/2; shadow.position.y = 0.012; g.add(shadow);
  }catch(e){}

  g.userData = { kind:'sprite', vid:true, mesh, mat, H:BODY, PH, PW, TEX, NF, GH, shadow,
    COLS, ROWS, ROW,
    scale:1, root:g, face:1, clip:first, ct:0, fi:-1, pose:'idle', pt:0, pop:0,
    off:{x:0,y:0}, rz:0, sq:0, flash:0, s:{}, motion:{x:0,y:0} };
  return g;
}

function animVid(m, pose, t, dt, flip){
  const u = m.userData; if (!u || !u.vid) return;
  const d = Math.min(0.05, dt || 0.016);
  if (u.pose !== pose){
    u.pose = pose; u.pt = 0;
    const nc = (VCLIP[pose] && u.NF[VCLIP[pose]]) ? VCLIP[pose] : 'idle';
    if (nc !== u.clip){ u.clip = nc; u.ct = 0; u.fi = -1; }  /* 同一条就接着播 */
  }
  u.pt += d; u.ct += d;

  const clip = u.clip, n = u.NF[clip] || 1, P = VPLAY[clip] || VPLAY.idle;
  let f = Math.floor(u.ct / P.d * n);
  f = P.loop ? ((f % n) + n) % n : Math.min(n - 1, Math.max(0, f));

  const M = VMOT[pose] || VMOT.idle;
  if (f !== u.fi || u.ci !== clip){
    const r = u.ROW[clip] || 0;
    /* 行从下往上数：UV 原点在左下角 */
    u.TEX.offset.set(f / u.COLS, 1 - (r + 1) / u.ROWS);
    u.mat.needsUpdate = true;
    if (f !== u.fi) u.pop = Math.max(u.pop, (M.pop || 0) * 0.6);
    u.fi = f; u.ci = clip;
  }

  const k = 1 - Math.pow(0.0001, d * (M.spd / 6));
  u.off.x += (M.x - u.off.x) * k;
  u.off.y += (M.y - u.off.y) * k;
  u.rz    += (M.rz - u.rz) * k;
  u.sq    += (M.sq - u.sq) * k;
  u.pop   *= Math.pow(0.0025, d);

  const fl = flip || 1;
  const sx = u.PW * (1 + u.sq * 0.5 + u.pop * 0.5) * fl;
  const sy = u.PH * (1 - u.sq + u.pop * 0.7);
  u.mesh.scale.set(sx, sy, 1);
  const shk = u.s.shake ? (Math.random() - 0.5) * u.s.shake : 0;
  u.mesh.rotation.z = u.rz * fl + shk * 0.12;
  u.root.userData.motion = { x: u.off.x + shk * 0.06, y: u.off.y };
  if (u.shadow){
    u.shadow.scale.set(u.PW * 0.74 * (1 - u.off.y * 0.5), u.PW * 0.20, 1);
    u.shadow.material.opacity = 0.40 * Math.max(0.18, 1 - u.off.y * 1.2);
  }

  const fast = (M.gh || 0) > 0 && u.pt < 0.26;
  for (let i = 0; i < u.GH.length; i++){
    const gh = u.GH[i];
    const a = fast ? (0.26 - i * 0.08) * Math.max(0, 1 - u.pt / 0.26) : 0;
    if (a > 0.005){
      gh.material.opacity = a;
      gh.material.map = u.mat.map; gh.material.needsUpdate = true;
      gh.scale.copy(u.mesh.scale);
      gh.rotation.z = u.mesh.rotation.z * (1 - (i + 1) * 0.18);
      gh.position.set(-M.x * (i + 1) * 0.11 * fl, -M.y * (i + 1) * 0.06, -0.012 * (i + 1));
      gh.visible = true;
    } else { gh.material.opacity = 0; gh.visible = false; }
  }
}
