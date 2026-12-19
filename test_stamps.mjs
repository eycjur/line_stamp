import test from 'node:test'
import assert from 'node:assert/strict'
import {generate,models} from './gateway.mjs'
import {cutout} from './stamps.mjs'

test('全モデルで台詞の改行指示を除き、指定の画質とサイズで生成する',async t=>{
  const requests = []
  t.mock.method(globalThis,'fetch',async (url,init)=>{
    const body = JSON.parse(init.body)
    requests.push(body)
    assert.equal(init.headers.Authorization,'Bearer test')
    assert.equal(init.redirect,'error')
    if (body.messages) {
      assert.equal(url,'https://ai-gateway.vercel.sh/v1/chat/completions')
      return Response.json({choices:[{message:{images:[{image_url:{url:'data:image/png;base64,AQ=='}}]}}]})
    }
    assert.equal(url,'https://ai-gateway.vercel.sh/v1/images/generations')
    return Response.json({data:[{b64_json:'AQ=='}]})
  })
  for (const model of Object.keys(models)) {
    const blob = await generate(['了解\\nです',model,1,'猫'],'{text}。{pose}','test')
    assert.equal(blob.size,1)
    const body = requests.at(-1)
    assert.equal(body.model,models[model])
    assert.equal(body.prompt ?? body.messages[0].content,'"了解です"。猫が正面から素直に反応')
  }
  assert.equal(requests[0].providerOptions.google.imageConfig.imageSize,'512')
  assert.equal(requests[1].quality,'low')
  assert.equal(requests[1].size,'1024x1024')
  assert.equal(requests[2].response_format,'b64_json')
  assert.equal(requests[2].size,'512x512')
})

test('緑の背景と透過済み画像から同じ領域を切り出す',()=>{
  for (const color of [[0,255,0,255],[72,212,72,255],[38,187,48,255],[0,0,0,0]]) {
    const data = new Uint8ClampedArray(100*100*4)
    for(let i=0;i<data.length;i+=4) data.set(color,i)
    for(let y=20;y<80;y++) for(let x=10;x<90;x++) data.set([255,0,0,255],4*(100*y+x))
    assert.deepEqual(cutout({width:100,height:100,data}),[10,20,80,60])
    assert.equal(data[3],0)
    assert.equal(data[4*5050+3],255)
  }
  assert.throws(()=>cutout({width:4,height:4,data:new Uint8ClampedArray(64).fill(255)}),/緑の背景/)
})

test('残高不足と画像なしを区別し、自動再送しない',async t=>{
  const request = t.mock.method(globalThis,'fetch',async ()=>new Response(null,{status:402}))
  const run = ()=>generate(['了解','flux',1,'猫'],'{text}。{pose}','test')
  await assert.rejects(run(),/402/)
  request.mock.mockImplementation(async ()=>Response.json({data:[]}))
  await assert.rejects(run(),/画像が返りません/)
  assert.equal(request.mock.callCount(),2)
})
