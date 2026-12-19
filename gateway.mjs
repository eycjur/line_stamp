export const models = {
  gemini:'google/gemini-3.1-flash-image',
  gpt:'openai/gpt-image-2',
  flux:'bfl/flux-2-pro'
}
export const animals = [
  '猫','柴犬','うさぎ','パンダ','レッサーパンダ','カワウソ','アザラシ','ペンギン',
  'ハリネズミ','リス','ハムスター','キツネ','タヌキ','コアラ','カピバラ','ラッコ',
  'ナマケモノ','アルパカ','シマエナガ','フクロウ','ひよこ','クマ','ゾウ','ブタ'
]
const poses = ['正面から素直に反応','全身で大げさに表現','控えめな目線で表現','小道具を一つ使いユーモラスに表現']

export async function generate([text, model, variant, animal], template, key, signal) {
  const phrase = text.replaceAll('\\n','')
  if (!phrase.trim()) throw Error('フレーズを入力してください')
  const prompt = template.replace('{pose}',animal+'が'+poses[variant-1])
    .replace('{text}',()=>JSON.stringify(phrase))
  const payload = {model:models[model]}
  if (model === 'gemini') {
    payload.messages = [{role:'user',content:prompt}]
    payload.providerOptions = {google:{imageConfig:{aspectRatio:'1:1',imageSize:'512'}}}
  } else {
    Object.assign(payload, {prompt,n:1}, model === 'gpt'
      ? {size:'1024x1024',quality:'low'}
      : {size:'512x512',response_format:'b64_json'})
  }
  const endpoint = model === 'gemini' ? 'chat/completions' : 'images/generations'
  const response = await fetch('https://ai-gateway.vercel.sh/v1/'+endpoint,{
    method:'POST', redirect:'error', credentials:'omit', cache:'no-store',
    headers:{Authorization:'Bearer '+key,'Content-Type':'application/json'},
    body:JSON.stringify(payload), signal
  })
  if (response.status === 402) throw Error('Gateway 402：残高と利用上限をご確認ください')
  if (!response.ok) throw Error('Gateway HTTP '+response.status)
  const body = await response.json()
  const encoded = model === 'gemini'
    ? body.choices?.[0]?.message?.images?.[0]?.image_url?.url?.split(',')[1]
    : body.data?.[0]?.b64_json
  if (!encoded) throw Error('生成先から画像が返りませんでした')
  const bytes = Uint8Array.from(atob(encoded), c=>c.charCodeAt(0))
  return new Blob([bytes])
}
