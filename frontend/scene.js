// Perspective projection of the enamel face, metal rim and raised tick.
(() => {
  const canvas = document.querySelector('canvas')
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  const reduced = matchMedia('(prefers-reduced-motion: reduce)')
  const {sin,cos,PI} = Math
  let x=0, y=0, tx=0, ty=0, visible=false, frame=0
  const shield = [[0,-88],[35,-74],[75,-65],[75,-17],[73,8],[67,29],[56,48],[41,65],[22,80],[0,93],[-22,80],[-41,65],[-56,48],[-67,29],[-73,8],[-75,-17],[-75,-65],[-35,-74]]
  const tick = [[-45,-2],[-31,-16],[-12,4],[31,-39],[46,-24],[-12,34]]
  function schedule() {
    if (!frame && visible && !document.hidden) frame = requestAnimationFrame(draw)
  }
  function draw(time) {
    frame = 0
    const t = reduced.matches ? 0 : time/1000
    x = reduced.matches ? 0 : x+(tx-x)*.09
    y = reduced.matches ? 0 : y+(ty-y)*.09
    const a = -.21 + x*.57 + sin(t*.9)*.11, b = .09-y*.4
    function point(u,v,z) {
      const h = u*sin(a)+z*cos(a)
      const scale = 540/(540-h*cos(b)-v*sin(b))
      return [(u*cos(a)-z*sin(a))*scale,(v*cos(b)-h*sin(b))*scale]
    }
    const size = canvas.width
    ctx.setTransform(size/344,0,0,size/344,size/2,size/2)
    ctx.clearRect(-172,-172,344,344)
    ctx.translate(0,5*sin(t*1.6))
    function face(points,s,z,...colors) {
      const paint = ctx.createLinearGradient(-50+x*50,-80,45+x*50,90)
      colors.forEach((color,i)=>paint.addColorStop(i/(colors.length-1),color))
      ctx.beginPath()
      for (const [u,v] of points) ctx.lineTo(...point(u*s,v*s,z))
      ctx.closePath()
      ctx.fillStyle = paint
      ctx.fill()
    }
    function orbit(front) {
      ctx.save()
      ctx.rotate(-.33+.1*y)
      ctx.strokeStyle = '#ffe9a67a'
      ctx.beginPath()
      ctx.ellipse(0,0,148,48,0,front?0:PI,front?PI:2*PI)
      ctx.stroke()
      for(let i=0;i<5;i++) {
        const angle=t*.44+i*2*PI/5
        if ((sin(angle)>0)!==front) continue
        ctx.beginPath()
        ctx.arc(148*cos(angle),48*sin(angle),i===0?5:2.5,0,2*PI)
        ctx.shadowColor='#ffd37e'
        ctx.shadowBlur=10
        ctx.fillStyle='#ffeaab'
        ctx.fill()
      }
      ctx.restore()
    }
    orbit(false)
    for(let z=-18;z<=8;z+=2) face(shield,1,z,'#ffedaf','#975020','#ffcf6e','#7b3814','#e5a345')
    face(shield,1,10,'#fff9df','#ffcf62','#fff9d9','#e48b27','#fff3b1')
    face(shield,.93,11,'#b96220','#ffeeb1','#b46326')
    face(shield,.89,12,'#8acaff','#3855f7','#171a80','#090e45')
    face(shield,.81,14,'#568bff','#293ee0','#131961')
    face(shield.slice(0,10),.81,14,'#ffffff45','#8fc2ff0a')
    for(let z=16;z<26;z+=2) face(tick,1,z,'#f9d790','#945222','#53312f')
    face(tick,1,27,'#fff','#fffbe6','#ffcd60')
    orbit(true)
    if (!reduced.matches) schedule()
  }
  new ResizeObserver(() => {
    canvas.width = canvas.height = Math.round(canvas.clientWidth*Math.min(devicePixelRatio,2))
    schedule()
  }).observe(canvas)
  new IntersectionObserver(([entry])=>{visible=entry.isIntersecting; schedule()}).observe(canvas)
  document.addEventListener('visibilitychange',schedule)
  reduced.addEventListener('change',schedule)
  window.addEventListener('pointermove',event=>{
    tx = 2*event.clientX/innerWidth-1
    ty = 2*event.clientY/innerHeight-1
  },{passive:true})
  document.addEventListener('pointerleave',()=>{tx=ty=0})
})()
