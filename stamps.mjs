function canvas(width,height) {
  const c = document.createElement('canvas')
  c.width = width
  c.height = height
  return c
}

// 画像の外周から背景の緑の強さを推定し、透過済みなら色を変えない。
export function cutout({width,height,data}) {
  const border = []
  let transparent = 0
  for (let i=0;i<data.length;i+=4) {
    if (!data[i+3]) transparent++
    const x = (i/4)%width
    if (!x || x===width-1 || i<width*4 || i>=data.length-width*4)
      border.push(data[i+1]-Math.max(data[i],data[i+2]))
  }
  const strength = border.sort((a,b)=>a-b)[Math.floor(border.length/2)]
  const remove = transparent < width*height*0.05
  if (remove && strength<65) throw Error('緑の背景を検出できませんでした')
  const cutoff = Math.min(165,strength*0.8)
  let left=width, top=height, right=-1, bottom=-1
  for (let i=0;i<data.length;i+=4) {
    if (remove) {
      const other = Math.max(data[i],data[i+2])
      const excess = Math.max(0,data[i+1]-other)
      data[i+3] = Math.min(data[i+3],330-330*excess/cutoff)
      data[i+1] = Math.min(data[i+1],other)
    }
    if (!data[i+3]) continue
    const x = (i/4)%width, y = Math.floor(i/4/width)
    left=Math.min(left,x)
    right=Math.max(right,x)
    top=Math.min(top,y)
    bottom=Math.max(bottom,y)
  }
  if (right<0) throw Error('背景以外の部分を検出できませんでした')
  return [left,top,right-left+1,bottom-top+1]
}

function caption(text) {
  const lines = text.split('\\n')
  const maxHeight = 130
  const label = canvas(300,maxHeight)
  const ctx = label.getContext('2d')
  ctx.textAlign = 'center'
  ctx.lineJoin = 'round'
  ctx.strokeStyle = 'white'
  ctx.fillStyle = '#252338'
  function measure(size) {
    const stroke = Math.max(1,Math.floor(size/10))
    ctx.font = '800 '+size+'px "Hiragino Sans","Yu Gothic","Noto Sans JP",sans-serif'
    const step = size+2*stroke
    const metrics = lines.map(line=>ctx.measureText(line))
    const above = Math.ceil(Math.max(...metrics.map((m,i)=>m.actualBoundingBoxAscent-i*step)))
    const below = Math.ceil(Math.max(...metrics.map((m,i)=>m.actualBoundingBoxDescent+i*step)))
    const height = above+below+2*stroke
    if (height>maxHeight || metrics.some(m=>Math.max(m.width/2,m.actualBoundingBoxLeft,m.actualBoundingBoxRight)+stroke>150)) return null
    return {stroke,step,above,height}
  }
  for (let size=56;size>=6;size--) {
    const fit = measure(size)
    if (!fit) continue
    // 元の枠に収まる最大サイズを基準に、複数行だけ縮小して再計測する。
    const layout = lines.length === 1 ? fit : measure(Math.max(6,Math.round(size*0.85)))
    if (!layout) continue
    const {stroke,step,above,height} = layout
    ctx.lineWidth = stroke*2
    lines.forEach((line,i)=>{
      const y = stroke+above+i*step
      ctx.strokeText(line,150,y)
      ctx.fillText(line,150,y)
    })
    return {label,height}
  }
  throw Error('文字が収まりません。フレーズを短くしてください。')
}

function fit(ctx,image,rect,cx,top,width,height) {
  const scale = Math.min(width/rect[2],height/rect[3])
  const w = Math.round(rect[2]*scale), h = Math.round(rect[3]*scale)
  ctx.imageSmoothingQuality = 'high'
  ctx.drawImage(image,...rect,Math.floor(cx-w/2),top,w,h)
  return h
}

export async function compose(blob,text) {
  const bitmap = await createImageBitmap(blob)
  const art = canvas(bitmap.width,bitmap.height)
  const ctx = art.getContext('2d')
  ctx.drawImage(bitmap,0,0)
  bitmap.close()
  const pixels = ctx.getImageData(0,0,art.width,art.height)
  const rect = cutout(pixels)
  ctx.putImageData(pixels,0,0)
  const {label,height} = caption(text)
  const stamp = canvas(320,320), tab = canvas(96,74)
  const available = 296-height
  const h = Math.min(available,Math.round(rect[3]*300/rect[2]))
  const y = 10+Math.floor((available-h)/2)
  const output = stamp.getContext('2d')
  output.drawImage(label,10,y)
  fit(output,art,rect,160,y+height+4,300,available)
  const tabHeight = Math.min(74,Math.round(rect[3]*96/rect[2]))
  fit(tab.getContext('2d'),art,rect,48,Math.floor((74-tabHeight)/2),96,74)
  return {stamp:stamp.toDataURL(),tab:tab.toDataURL()}
}

export async function archive(selected,zipSync) {
  const files = {}
  const bytes = url=>Uint8Array.from(atob(url.split(',')[1]),c=>c.charCodeAt(0))
  const main = canvas(240,240)
  const first = new Image()
  first.src = selected[0].stamp
  await first.decode()
  fit(main.getContext('2d'),first,[0,0,320,320],120,0,240,240)
  files['main.png'] = bytes(main.toDataURL())
  files['tab.png'] = bytes(selected[0].tab)
  selected.forEach(({stamp},i)=>{files[String(i+1).padStart(2,'0')+'.png']=bytes(stamp)})
  return new Blob([zipSync(files,{level:0})],{type:'application/zip'})
}
