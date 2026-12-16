const find = selector => document.querySelector(selector)
const output = find('#output')
const dialog = find('dialog')
const query = find('#query')
let request = 0
let currentLanguage = localStorage.getItem('campuscheck-language') || 'en'
let lastReport = null
let lastSearch = null
let pendingSearch = false
let outputState = null
let scanState = null
let invalidField = null
let invalidState = null
let coverageData = null
let coverageFailed = false
const catalogue = window.CAMPUSCHECK_CATALOGUE
const languageTags = {en:'en-IN',hi:'hi-IN',kn:'kn-IN'}
const supportedLanguages = ['en','hi','kn']
if (!supportedLanguages.includes(currentLanguage)) currentLanguage = 'en'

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

function t(key, values = {}) {
  const template = catalogue[currentLanguage]?.[key] ?? catalogue.en[key] ?? key
  return template.replace(/\{(\w+)\}/g, (match, name) => values[name] ?? match)
}

function translatedValue(group, value) {
  const key = group + '.' + value
  return catalogue[currentLanguage]?.[key] ?? catalogue.en[key] ?? value
}

function formatNumber(value) {
  return new Intl.NumberFormat(languageTags[currentLanguage]).format(value)
}

function formatDate(value) {
  return new Date(value).toLocaleString(languageTags[currentLanguage])
}

function validationMessage(field) {
  const validity = field.validity
  if (validity.valueMissing) return ['validation.required', {}]
  if (validity.tooShort) return ['validation.tooShort', {min:formatNumber(field.minLength)}]
  if (validity.tooLong) return ['validation.tooLong', {max:formatNumber(field.maxLength)}]
  if (validity.typeMismatch && field.type === 'email') return ['validation.email', {}]
  if (validity.rangeUnderflow) return ['validation.min', {min:formatNumber(field.min)}]
  if (validity.rangeOverflow) return ['validation.max', {max:formatNumber(field.max)}]
  if (validity.badInput) return ['validation.number', {}]
  return ['validation.invalid', {}]
}

function setOutputMessage(key, values = {}, fallback = '') {
  outputState = {key, values, fallback}
  output.textContent = key ? t(key, values) : fallback
}

function setScanMessage(key, fallback = '') {
  scanState = {key, fallback}
  find('#scan').textContent = key ? t(key) : fallback
}

const errorKeys = {
  'Log in to continue.':'error.login',
  'Check your search and retry.':'error.search',
  'Check the optional fields and try again.':'error.optional',
  'Enter a valid website.':'error.invalidWebsite',
  'Use a QR image smaller than 5 MB.':'error.qrSize',
  'No QR found. Crop the code or paste the decoded link.':'error.qrMissing'
}

function localizeError(message, fallbackKey) {
  const key = errorKeys[message]
  if (key) return t(key)
  return message || t(fallbackKey)
}

const reasonKeys = {
  'The name overlaps multiple records. Confirm the address in the UGC notice.':'reason.overlap',
  'This name appears on the UGC warning list. Compare the listed address with the institution.':'reason.warning',
  'The institution matches a UGC university record. Programme approval requires a separate check.':'reason.recognized',
  'A unique UGC match is needed. Try the full registered name or official website.':'reason.uniqueMatch',
  'The selected course and year match AICTE approval and the VTU order.':'reason.courseMatch',
  'Both website and admission checks flagged this offer. Confirm the offer directly with the institution.':'reason.twoFlags'
}

function translateReason(reason) {
  const key = reasonKeys[reason]
  if (key) return t(key)
  const suffix = ' needs review. A single warning cannot establish fraud.'
  if (reason.endsWith(suffix)) {
    const title = reason.slice(0, -suffix.length)
    return t('reason.singleFlag', {check:translatedValue('check', title)})
  }
  return reason
}

function applyTranslations() {
  document.documentElement.lang = currentLanguage
  document.title = t('page.title')
  document.querySelectorAll('[data-i18n]').forEach(element => {
    element.textContent = t(element.dataset.i18n)
  })
  document.querySelectorAll('[data-i18n-placeholder]').forEach(element => {
    element.placeholder = t(element.dataset.i18nPlaceholder)
  })
  document.querySelectorAll('[data-i18n-aria-label]').forEach(element => {
    element.setAttribute('aria-label', t(element.dataset.i18nAriaLabel))
  })
  find('#language').value = currentLanguage
  if (scanState) setScanMessage(scanState.key, scanState.fallback)
  if (invalidField && invalidState) invalidField.setCustomValidity(t(invalidState.key,invalidState.values))
  if (coverageData) renderCoverage(coverageData)
  else if (coverageFailed) find('#cards').textContent = t('coverage.unavailable')
  if (lastReport) renderReport(lastReport, lastSearch, false)
  else if (pendingSearch) setOutputMessage('output.checking')
  else if (outputState) setOutputMessage(outputState.key, outputState.values, outputState.fallback)
}

function renderCoverage(data) {
  const labels = {
    ugc:'coverage.label.ugc',
    warnings:'coverage.label.warnings',
    aishe:'coverage.label.aishe',
    C:'coverage.label.C',
    S:'coverage.label.S',
    autonomy:'coverage.label.autonomy'
  }
  const cards = find('#cards')
  cards.replaceChildren()
  for (const [key, item] of Object.entries(data)) {
    const card = add(cards,'article','')
    add(card,'span',labels[key] ? t(labels[key]) : key)
    add(card,'strong',formatNumber(item.count))
    link(card,...item.source)
  }
  find('#date').textContent = t('coverage.date',{date:data.ugc.fetched})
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
  if (!response.ok) throw Error(localizeError(
    typeof data.detail === 'string' ? data.detail : '',
    'error.search'
  ))
  return data
}

function evidence(grid, check, index) {
  const card = add(grid,'article','')
  card.id = 'evidence-'+index
  card.tabIndex = -1
  const row = add(card,'div','','row')
  add(row,'strong',translatedValue('check',check.title))
  add(row,'b',translatedValue('status',check.status),check.status)
  add(card,'p',check.evidence)
  if (check.sources?.length) {
    for (const source of check.sources) link(card,source.source,source.url)
  } else link(card,check.source,check.url)
  add(card,'small',t('output.checkedAt',{date:formatDate(check.checked_at)}))
}

function setLanguage(language) {
  currentLanguage = supportedLanguages.includes(language) ? language : 'en'
  localStorage.setItem('campuscheck-language',currentLanguage)
  applyTranslations()
}

find('#language').onchange = event => setLanguage(event.target.value)
applyTranslations()

const coverage = get('coverage').then(data => {
  coverageData = data
  renderCoverage(data)
  return data
}).catch(() => {
  coverageFailed = true
  find('#cards').textContent = t('coverage.unavailable')
  return null
})


const form = find('form')
const checklist = ['checklist.1','checklist.2','checklist.3','checklist.4','checklist.5','checklist.6']

form.elements.founded.max = new Date().getFullYear()
function clearAddress() {
  history.replaceState(null, '', location.pathname)
}

function renderReport(report, data, scroll = true) {
  const checklistState = Array.from(output.querySelectorAll('#checklist input'),input => input.checked)
  outputState = null
  output.replaceChildren()
  const summary = add(output,'article','')
  const row = add(summary,'div','','row')
  add(row,'h2',report.name)
  add(row,'b',translatedValue('verdict',report.verdict),{'Likely Fake':'fail',Genuine:'pass'}[report.verdict])
  add(summary,'p',translateReason(report.reason))
  const notice = report.checks[0].sources?.find(source => source.source.includes('IIPM'))
  if (notice) link(summary,notice.source,notice.url)
  if (data.offer || data.email || data.qr || data.website || data.founded) {
    add(summary,'small',t('output.detailsPrivate'))
  }
  if (data.programme) {
    add(summary,'strong',t('output.programmeIntake',{programme:data.programme,year:data.year}))
  }
  const totals = report.totals
  const known = totals.pass + totals.fail
  add(summary,'strong',t('output.checksResolved',{count:formatNumber(known)}),'coverageTitle')
  const strip = add(summary,'div','','signals')
  for (const [index,check] of report.checks.entries()) {
    const segment = add(strip,'button','',check.status)
    segment.title = translatedValue('check',check.title)+' · '+translatedValue('status',check.status)
    segment.setAttribute('aria-label',segment.title)
    segment.onclick = () => {
      const card = find('#evidence-'+index)
      card.focus({preventScroll:true})
      card.scrollIntoView({block:'center'})
    }
  }
  add(summary,'p',t('output.totals',{
    pass:formatNumber(totals.pass),
    fail:formatNumber(totals.fail),
    unknown:formatNumber(totals.unknown)
  }))
  if (report.report_id) {
    const download = add(summary,'a',t('output.downloadPdf'),'download')
    download.href = '/api/history/'+report.report_id+'/pdf'
  } else add(summary,'small',t('error.reportStorage'))
  add(summary,'small',t('output.supportingScore',{score:formatNumber(report.score)}))
  for (const name of report.suggestions) {
    add(summary,'button',t('output.try',{name})).onclick = () => search(name)
  }
  add(summary,'small',t('output.dataAsOf',{date:report.fetched}))
  add(summary,'small',t('output.disclaimer'))
  add(summary,'button',t('output.print')).onclick = () => window.print()
  for (const [title,indices] of [
    ['output.registryChecks',[0,1,2,6]],
    ['output.supportingEvidence',[3,4,5,7,9,10]],
    ['output.manualVerification',[8]]
  ]) {
    add(output,'h2',t(title))
    const grid = add(output,'div','','grid')
    for (const i of indices) evidence(grid,report.checks[i],i)
  }
  const manual = add(output,'article','')
  manual.id = 'checklist'
  add(manual,'h2',t('output.checklistTitle'))
  for (const [index,key] of checklist.entries()) {
    const line = add(manual,'label','')
    const checkbox = add(line,'input','')
    checkbox.type = 'checkbox'
    checkbox.checked = checklistState[index] || false
    add(line,'span',t(key))
  }
  if (scroll) output.scrollIntoView({behavior:'auto'})
}

async function search(value) {
  const current = ++request
  query.value = value
  const data = Object.fromEntries(new FormData(form))
  data.save = true
  find('#personal').hidden = true
  data.founded = data.founded || null
  clearAddress()
  lastReport = null
  lastSearch = null
  pendingSearch = true
  setOutputMessage('output.checking')
  try {
    const response = await detectorFetch('assess', {
      method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(data)
    })
    const report = await response.json()
    if (current !== request) return
    if (!response.ok) {
      throw Error(typeof report.detail === 'string'
        ? report.detail
        : 'Check the optional fields and try again.')
    }
    pendingSearch = false
    lastReport = report
    lastSearch = data
    renderReport(report,data)
    if (report.report_id) document.dispatchEvent(new Event('reportschanged'))
  } catch (error) {
    if (current === request) {
      pendingSearch = false
      const key = errorKeys[error.message]
      setOutputMessage(key || null, {}, key ? '' : error.message)
    }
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
  setScanMessage('scan.reading')
  try {
    const response = await detectorFetch('qr',{method:'POST',body})
    const data = await response.json()
    if (id !== scanId) return
    form.elements.qr.value = data.qr || ''
    if (data.qr) setScanMessage('scan.decoded')
    else {
      const key = errorKeys[data.detail]
      setScanMessage(key || null,key ? '' : localizeError(data.detail,'error.qrMissing'))
    }
  } catch {
    if (id === scanId) setScanMessage('error.qrUnavailable')
  }
}
function clearResults() {
  scanId++
  request++
  if (invalidField) invalidField.setCustomValidity('')
  lastReport = null
  lastSearch = null
  pendingSearch = false
  outputState = null
  scanState = null
  invalidField = null
  invalidState = null
  find('#image').value = ''
  find('#scan').textContent = ''
  output.replaceChildren()
}
form.addEventListener('input', event => {
  if (typeof event.target.setCustomValidity === 'function') {
    event.target.setCustomValidity('')
    if (invalidField === event.target) {
      invalidField = null
      invalidState = null
    }
  }
})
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
  invalidField = event.target
  const [key, values] = validationMessage(event.target)
  invalidState = {key,values}
  event.target.setCustomValidity(t(key,values))
  setOutputMessage(key,values)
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
  form.querySelector('button').textContent = t('search.submit')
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
  show(t('source.dialogTitle'),t('source.dialogText'))
  for (const item of Object.values(data || {})) link(add(find('dialog div'),'p',''),...item.source)
}
find('#help').onclick = () => show(t('help.dialogTitle'),t('help.dialogText'))
