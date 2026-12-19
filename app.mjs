import {models, animals, generate} from './gateway.mjs'
import {compose, archive} from './stamps.mjs'
import {zipSync} from './fflate.mjs'
import {seal, unlock, browserKey} from "./vault.mjs"
const get = id => document.getElementById(id)
const selected = new Set()
const rows = new Map()
let template
let targets = []
let sending = null
get('preferences').onclick = ()=>get('preferencesDialog').showModal()
get('close').onclick = ()=>get('preferencesDialog').close()
const storageKey = 'stamp.gateway'
let apiKey = ''
async function showKey(){
  apiKey = ''
  plan()
  const saved = localStorage.getItem(storageKey)
  get('secret').value = get('pass').value = ''
  get('credentials').hidden = !!saved
  get('forget').hidden = !saved
  get('newKey').hidden = !!saved
  get('legacy').hidden = true
  get('openKey').textContent = '暗号化して保存'
  get('keyStatus').textContent = 'このブラウザに暗号化して保存し、次回から自動で読み込みます。'
  if(!saved) return
  try{
    if(!JSON.parse(saved).automatic){
      get('credentials').hidden = false
      get('legacy').hidden = false
      get('openKey').textContent = '自動読み込みに移行'
      get('keyStatus').textContent = '初回のみ以前のパスフレーズを入力してください。'
      return
    }
    const secret = await unlock(saved,await browserKey('read'))
    if(localStorage.getItem(storageKey)!==saved) return
    apiKey = secret
    get('keyStatus').textContent = 'APIキーを設定済みです。'
    plan()
  }catch{
    get('keyStatus').textContent = '読み込めません。保存したキーを削除して再登録してください。'
  }
}
get('openKey').onclick = async ()=>{
  const saved = localStorage.getItem(storageKey)
  let secret = get('secret').value.trim()
  if(!saved && !/^[!-~]+$/.test(secret)) return get('secret').focus()
  get('openKey').disabled = get('forget').disabled = true
  try{
    if(saved) secret = await unlock(saved,get('pass').value)
    const record = JSON.parse(await seal(secret,await browserKey('create')))
    if(localStorage.getItem(storageKey)!==saved) return
    localStorage.setItem(storageKey,JSON.stringify({...record,automatic:true}))
    await showKey()
  }catch{
    get('pass').value = ''
    get('keyStatus').textContent = saved ? '移行できません。パスフレーズを確認してください。' : '保存できませんでした。'
  }finally{
    get('openKey').disabled = get('forget').disabled = false
  }
}
get('forget').onclick = async ()=>{
  if(!confirm('このブラウザに保存したAPIキーを削除しますか？')) return
  localStorage.removeItem(storageKey)
  await showKey()
  await browserKey('delete')
}
window.addEventListener('storage',event=>{
  if(event.key === storageKey || event.key === null) showKey()
})
window.addEventListener('pageshow',showKey)
const usdPerImage = {gemini:0.045,gpt:0.006,flux:0.030}
function estimate(items){
  const usd = items.reduce((sum,item)=>sum+usdPerImage[item.model],0)
  return '約'+Math.round(162*usd).toLocaleString('ja-JP')+'円'
}
function plan(){
  if(!template) return
  const texts = new Set(get('words').value.split('\n').map(line=>line.trim()).filter(Boolean))
  const models = get('models').querySelectorAll('input:checked')
  targets = []
  for(const text of texts){
    for(const {value:model} of models){
      const group = rows.get(text)?.groups.get(model)
      for(let i=0;i<4;i++){
        if(!group?.[i].result) targets.push({text,model,i})
      }
    }
  }
  get('hint').textContent = !apiKey ? '右上の「設定」でAPIキーを登録してください。'
    : texts.size && models.length && !targets.length ? '入力した候補はすべて生成済みです。' : ''
  if(!sending) get('cost').textContent = targets.length ? estimate(targets) : ''
  get('generate').textContent = sending ? '生成中…' : targets.length ? targets.length+'枚を生成する' : '生成する'
  get('generate').disabled = sending || !apiKey || !targets.length
}
function update(){
  get('count').textContent = selected.size + '枚 選択中'
  get('save').disabled = !selected.size
}
function reset(){
  sending?.abort()
  sending = null
  get('words').value = ''
  for(const model of get('models').querySelectorAll('input')) model.checked = model.defaultChecked
  selected.clear()
  rows.clear()
  get('gallery').replaceChildren()
  update()
  plan()
}
get('reset').onclick = ()=>{
  reset()
  window.scrollTo(0,0)
}
window.addEventListener('pagehide',reset)
get('words').oninput = get('models').onchange = plan
function candidate({text,model,i}){
  if(!rows.has(text)){
    const row = document.createElement('section')
    const title = document.createElement('h2')
    title.textContent = text
    row.append(title)
    get('gallery').append(row)
    rows.set(text,{row,groups:new Map()})
  }
  const {row,groups} = rows.get(text)
  if(!groups.has(model)){
    const heading = document.createElement('h3')
    heading.textContent = models[model]
    const grid = document.createElement('div')
    grid.className = 'grid'
    row.append(heading,grid)
    const remaining = [...animals]
    groups.set(model,Array.from({length:4},()=>{
      const [animal] = remaining.splice(Math.floor(Math.random()*remaining.length),1)
      const button = document.createElement('button')
      button.disabled = true
      button.setAttribute('aria-pressed',false)
      grid.append(button)
      return {button,animal}
    }))
  }
  const slot = groups.get(model)[i]
  slot.button.textContent = '生成待ち'
  return {button:slot.button,slot,target:[text,model,i+1,slot.animal]}
}
function showCandidate({button,slot,target},result){
  slot.result = result
  const image = new Image()
  image.alt = target[0]+' '+target[1]+' 候補 '+target[2]
  image.src = result.stamp
  button.replaceChildren(image)
  button.disabled = false
  button.onclick = ()=>{
    if(selected.has(result)) selected.delete(result)
    else selected.add(result)
    button.setAttribute('aria-pressed',selected.has(result))
    update()
  }
}
async function render(item,key,signal){
  item.button.textContent = '生成中…'
  try{
    const blob = await generate(item.target,template,key,signal)
    const result = await compose(blob,item.target[0])
    if(!signal.aborted) showCandidate(item,result)
  }catch(error){
    if(!signal.aborted) item.button.textContent = error.message
  }
}
get('generate').onclick = async ()=>{
  const controller = new AbortController()
  sending = controller
  const queue = targets.map(candidate)
  const key = apiKey
  // 表示順はフレーズ別に保ち、送信順だけ候補番号・モデル・フレーズの順にする。
  const modelOrder = Object.keys(models)
  queue.sort(({target:a},{target:b})=>a[2]-b[2] || modelOrder.indexOf(a[1])-modelOrder.indexOf(b[1]))
  plan()
  for(let offset=0;offset<queue.length && !controller.signal.aborted;offset+=12){
    await Promise.all(queue.slice(offset,offset+12).map(item=>render(item,key,controller.signal)))
  }
  if(sending===controller){
    sending = null
    plan()
  }
}
get('save').onclick = async ()=>{
  try{
    const zip = await archive([...selected],zipSync)
    const link = document.createElement('a')
    link.href = URL.createObjectURL(zip)
    link.download = 'stamps.zip'
    link.click()
    setTimeout(()=>URL.revokeObjectURL(link.href),10000)
  }catch(error){alert(error.message)}
}
fetch('./stamp_prompt.md').then(response=>{
  if(!response.ok) throw Error()
  return response.text()
}).then(prompt=>{
  template = prompt
  plan()
}).catch(()=>{get('hint').textContent='生成プロンプトを取得できませんでした。'})
