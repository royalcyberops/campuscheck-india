(() => {
  const panel = find('#personal')
  let version = 0
  let latest = 0
  const recent = find('#recent')
  find('#recent button').onclick = () => find('#history').click()
  async function recentReports() {
    const token = ++latest
    try {
      const items = await get('history')
      if (token !== latest) return
      const list = find('#recent .items')
      list.replaceChildren()
      for (const item of items.slice(0,3)) {
        const pdf = add(list,'a','')
        pdf.href = '/api/history/'+item.id+'/pdf'
        add(pdf,'strong',item.name)
        add(pdf,'small',item.verdict+' · Download PDF ↓')
      }
      recent.hidden = !items.length
    } catch {
      if (token === latest) recent.hidden = true
    }
  }
  document.addEventListener('reportschanged',recentReports)
  recentReports()

  async function openPanel(path, title, render) {
    const current = ++version
    panel.hidden = false
    panel.replaceChildren()
    const header = add(panel,'div','','row')
    add(header,'h2',title)
    add(header,'button','Close ×').onclick = () => { panel.hidden = true }
    const status = add(panel,'p','Loading…')
    panel.scrollIntoView({behavior:'auto'})
    try {
      const response = await detectorFetch(path)
      if (!response.ok) throw Error('Could not load this view. Please try again.')
      const data = await response.json()
      if (current !== version) return
      status.remove()
      render(data)
    } catch (error) {
      if (current === version) add(panel,'p',error.message)
      status.remove()
    }
  }

  function historyList(items) {
    add(panel,'p',items.length ? 'Your 10 most recent reports. Search again to check for changes.' : 'Your first search will appear here.')
    for (const item of items) {
      const card = add(panel,'article','')
      const title = add(card,'div','','row')
      add(title,'strong',item.name)
      add(title,'b',item.verdict,{'Likely Fake':'fail',Genuine:'pass'}[item.verdict])
      const course = item.programme ? item.programme+' · '+item.intake+' · ' : ''
      add(card,'p',course+new Date(item.saved).toLocaleString())
      add(card,'a','Download PDF').href = '/api/history/'+item.id+'/pdf'
      add(card,'button','Search again').onclick = () => {
        resetInputs()
        form.elements.programme.value = item.programme
        form.elements.year.value = item.intake
        find('#fields').open = Boolean(item.programme)
        search(item.name)
      }
      const remove = add(card,'button','Delete')
      remove.onclick = async () => {
        if (!confirm('Delete this saved report?')) return
        try {
          const response = await detectorFetch('history/'+item.id,{method:'DELETE'})
          if (!response.ok) throw Error()
          card.remove()
          recentReports()
          if (!panel.querySelector('article')) find('#history').click()
        } catch {
          remove.textContent = 'Delete failed. Retry'
        }
      }
    }
  }

  function research(data) {
    add(panel,'p',data.accounts+' registered accounts · '+data.reports+' saved reports')
    const card = add(panel,'article','')
    add(card,'strong','Held-out evaluation')
    add(card,'p',data.train+' training rows · '+data.test+' test rows · '+data.fake_test+' warning entries')
    const table = add(add(card,'div','','tablewrap'),'table','')
    const header = add(table,'tr','')
    for (const title of ['Method','Fake precision','Recall','F1','Missed','False alarms']) add(header,'th',title)
    const percent = value => (value*100).toFixed(1)+'%'
    for (const [name, model] of Object.entries(data.models)) {
      const row = add(table,'tr','')
      const fake = model.metrics['1']
      const precision = model.fake_precision_defined ? percent(fake.precision) : 'Undefined'
      for (const cell of [name,precision,percent(fake.recall),percent(fake['f1-score']),model.matrix[1][0],model.matrix[0][1]]) add(row,'td',cell)
    }
    add(card,'p','The weighted models flag many genuine institutions with missing evidence. Student searches use registry rules.')
    const coverage = add(card,'details','')
    add(coverage,'summary','Measured rows by evidence family')
    for (const [key,stats] of Object.entries(data.families)) add(coverage,'p',key.toUpperCase()+' · '+stats.measured+' / '+data.test)
    const queue = add(panel,'article','')
    function next() {
      queue.replaceChildren()
      add(queue,'strong','False positives · '+data.pending.length+' of '+data.cases+' cases pending')
      const entry = data.pending[0]
      if (!entry) return
      add(queue,'h2',entry.name)
      add(queue,'p',entry.models.join(' · '))
      link(queue,'Check registry record',entry.source)
      const note = add(queue,'textarea','')
      note.placeholder = 'Record the evidence you checked and your findings'
      note.setAttribute('aria-label','Review note')
      note.maxLength = 400
      const save = add(queue,'button','Save review and continue')
      const error = add(queue,'small','')
      save.onclick = async () => {
        if (note.value.trim().length<5) {
          error.textContent = 'Enter a short review before continuing.'
          return
        }
        save.disabled = true
        try {
          const response = await detectorFetch('admin/review/'+entry.id,{
            method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({note:note.value})
          })
          if (!response.ok) throw Error()
          data.pending.shift()
          next()
        } catch {
          error.textContent = 'Review could not be saved. Refresh the queue and retry.'
          save.disabled = false
        }
      }
    }
    next()
  }
  find('#history').onclick = () => openPanel('history','My reports',historyList)
  find('#admin').onclick = () => openPanel('admin','Research dashboard',research)
  detectorFetch('profile').then(response => response.json()).then(profile => {
    find('#admin').hidden = !profile.admin
  }).catch(() => { find('#admin').hidden = true })
})()
