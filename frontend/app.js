const find = selector => document.querySelector(selector)
const output = find('#output')
const dialog = find('dialog')
const query = find('#query')
let request = 0

function add(parent, tag, text, className = '') {
  const element = document.createElement(tag)
  element.textContent = text
  element.className = className
  parent.append(element)
  return element
}

function link(parent, text, url) {
  const anchor = add(parent, 'a', text + ' ↗')
  anchor.href = url
  anchor.target = '_blank'
  anchor.rel = 'noopener noreferrer'
}

async function detectorFetch(path, options) {
  const response = await fetch('/api/' + path, options)
  if (response.status === 401) {
    location.reload()
    throw Error('Log in to continue.')
  }
  return response
}

async function get(path) {
  const response = await detectorFetch(path)
  const data = await response.json()
  if (!response.ok) throw Error(typeof data.detail === 'string' ? data.detail : 'Check your search and retry.')
  return data
}

const coverage = get('coverage').then(data => {
  const labels = {ugc:'UGC universities', warnings:'UGC warning entries', aishe:'AISHE universities',C:'Colleges',S:'Standalone institutes',autonomy:'UGC autonomy records'}
  for (const [key, item] of Object.entries(data)) {
    const card = add(find('#cards'),'article','')
    add(card,'span',labels[key])
    add(card,'strong',item.count.toLocaleString('en-IN'))
    link(card,...item.source)
  }
  find('#date').textContent = 'Registry snapshots fetched ' + data.ugc.fetched
  return data
}).catch(() => {find('#cards').textContent = 'Registry coverage unavailable.'})

function evidence(grid, check, index) {
  const card = add(grid,'article','')
  card.id = 'evidence-'+index
  card.tabIndex = -1
  const row = add(card,'div','','row')
  add(row,'strong',check.title)
  add(row,'b',check.status,check.status)
  add(card,'p',check.evidence)
  if (check.sources?.length) {
    for (const source of check.sources) link(card,source.source,source.url)
  } else link(card,check.source,check.url)
  add(card,'small','Checked ' + new Date(check.checked_at).toLocaleString())
}


const form = find('form')
const checklist = [
  'Find the campus on Maps, compare recent photos and reviews, and visit the address.',
  'Call a number from an independent directory and confirm the admission offer.',
  'Verify the course, year, affiliation order and approval QR with the issuing bodies.',
  'Check degree records through NAD or DigiLocker and confirm recognition claims.',
  'Question accelerated or guaranteed degrees and promises of admission without exams.',
  'Review cash-only fees, lump sums and urgent payment demands before sending money.'
]

form.elements.founded.max = new Date().getFullYear()
function clearAddress() {
  history.replaceState(null, '', location.pathname)
}

async function search(value) {
  const current = ++request
  query.value = value
  const data = Object.fromEntries(new FormData(form))
  data.save = true
  find('#personal').hidden = true
  data.founded = data.founded || null
  clearAddress()
  output.textContent = 'Checking registry records and website evidence…'
  try {
    const response = await detectorFetch('assess', {
      method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(data)
    })
    const report = await response.json()
    if (current !== request) return
    if (!response.ok) throw Error(typeof report.detail === 'string' ? report.detail : 'Check the optional fields and try again.')
    output.replaceChildren()
    const summary = add(output,'article','')
    const row = add(summary,'div','','row')
    add(row,'h2',report.name)
    add(row,'b',report.verdict,{'Likely Fake':'fail',Genuine:'pass'}[report.verdict])
    add(summary,'p',report.reason)
    const notice = report.checks[0].sources?.find(source => source.source.includes('IIPM'))
    if (notice) link(summary,notice.source,notice.url)
    if (data.offer || data.email || data.qr || data.website || data.founded) {
      add(summary,'small','Details stay out of the URL. Reloading clears the form.')
    }
    if (data.programme) add(summary,'strong',data.programme+' · '+data.year+' intake')
    const totals = report.totals
    const known = totals.pass + totals.fail
    add(summary,'strong',known+' of 11 checks resolved','coverageTitle')
    const strip = add(summary,'div','','signals')
    for (const [index,check] of report.checks.entries()) {
      const segment = add(strip,'button','',check.status)
      segment.title = check.title+' · '+check.status
      segment.setAttribute('aria-label',segment.title)
      segment.onclick = () => {
        const card = find('#evidence-'+index)
        card.focus({preventScroll:true})
        card.scrollIntoView({block:'center'})
      }
    }
    add(summary,'p',totals.pass+' passed · '+totals.fail+' failed · '+totals.unknown+' unknown / manual. Select a bar to inspect a check.')
    if (report.report_id) {
      document.dispatchEvent(new Event('reportschanged'))
      const download = add(summary,'a','Download PDF','download')
      download.href = '/api/history/'+report.report_id+'/pdf'
    } else add(summary,'small','Report storage unavailable. Use Print to save this result.')
    add(summary,'small','Supporting score '+report.score+' · Six supporting checks each add 1 for pass, subtract 1 for fail and count 0 for unknown. Registry rules determine the verdict.')
    for (const name of report.suggestions) add(summary,'button','Try '+name).onclick = () => search(name)
    add(summary,'small','Data as of '+report.fetched+' (retrieved) · UGC warnings Feb 2026 · AISHE 2022–23')
    add(summary,'small','This is a verification verdict, not a legal ruling.')
    add(summary,'button','Print verdict and checklist').onclick = () => window.print()
    for (const [title,indices] of [['Registry checks',[0,1,2,6]],['Supporting evidence',[3,4,5,7,9,10]],['Manual verification',[8]]]) {
      add(output,'h2',title)
      const grid = add(output,'div','','grid')
      for (const i of indices) evidence(grid,report.checks[i],i)
    }
    const manual = add(output,'article','')
    manual.id = 'checklist'
    add(manual,'h2','Checks you can do before paying fees')
    for (const text of checklist) {
      const line = add(manual,'label','')
      add(line,'input','').type = 'checkbox'
      add(line,'span',text)
    }
    output.scrollIntoView({behavior:'auto'})
  } catch (error) {
    if (current === request) output.textContent = error.message
  }
}
let scanId = 0
find('#image').onchange = async event => {
  const file = event.target.files[0]
  const id = ++scanId
  form.elements.qr.value = ''
  if (!file) return
  const body = new FormData()
  body.append('file',file)
  find('#scan').textContent = 'Reading QR…'
  try {
    const response = await detectorFetch('qr',{method:'POST',body})
    const data = await response.json()
    if (id !== scanId) return
    form.elements.qr.value = data.qr || ''
    find('#scan').textContent = data.qr ? 'QR decoded. Verify the details below.' : data.detail
  } catch {
    if (id === scanId) find('#scan').textContent = 'Image unavailable. Paste the QR link.'
  }
}
function clearResults() {
  scanId++
  request++
  find('#image').value = ''
  find('#scan').textContent = ''
  output.replaceChildren()
}
form.onreset = () => {
  clearResults()
  clearAddress()
}
function resetInputs() {
  clearResults()
  for (const field of form.elements) {
    if (field.name) field.value = field.defaultValue
  }
  find('#fields').open = false
}
clearAddress()
document.addEventListener('invalid', event => {
  if (event.target.form !== form) return
  clearResults()
  clearAddress()
  if (event.target.closest('#fields')) find('#fields').open = true
  output.textContent = event.target.validationMessage
}, true)
form.onsubmit = event => {
  event.preventDefault()
  search(query.value.trim())
}
document.querySelectorAll('.examples button').forEach(button => {
  button.onclick = () => {
    resetInputs()
    if (button.textContent.startsWith('Jain')) {
      form.elements.programme.value = 'CSE'
      find('#fields').open = true
    }
    search(button.textContent)
  }
})
form.dataset.ready = 'true'
if (form.dataset.pending) {
  form.querySelector('button').textContent = 'Verify →'
  form.requestSubmit()

}
function show(title, text) {
  find('dialog h2').textContent = title
  find('dialog div').textContent = text
  dialog.showModal()
}
find('#close').onclick = () => dialog.close()
find('#sources').onclick = async () => {
  const data = await coverage
  show('Data sources','AISHE covers 2022–23. UGC autonomy periods are checked against the academic year starting in July. Course approval and VTU orders cover Jain College of Engineering, Belagavi. NAAC and NBA records cover MITE. NIRF includes 28 selected university ranks from 2025. Missing entries remain unknown.')
  for (const item of Object.values(data || {})) link(add(find('dialog div'),'p',''),...item.source)
}
find('#help').onclick = () => show('How it works','A unique UGC match or matched AICTE and VTU course records support Genuine. A UGC warning without conflicting records or failures in both website and admission checks trigger Likely Fake. One weak warning gives Unverified. Similar names at 88% or higher are suggestions only. Counts describe evidence coverage. The research models do not decide verdicts.')
