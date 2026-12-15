(() => {
  const byId = id => document.getElementById(id)
  const fields = byId('credentials')
  const error = byId('auth-error')
  let mode = 'login'

  function openForm(action) {
    mode = action
    const signup = mode === 'signup'
    fields.reset()
    fields.elements.password.type = 'password'
    byId('reveal').textContent = 'Show'
    error.textContent = ''
    byId('auth-title').textContent = signup ? 'Create your account' : 'Welcome back'
    byId('continue').textContent = signup ? 'Create account' : 'Log in'
    byId('repeat').hidden = !signup
    fields.elements.confirmation.required = signup
    fields.elements.password.autocomplete = signup ? 'new-password' : 'current-password'
    byId('switch').textContent = signup ? 'Already registered? Log in' : 'New here? Sign up'
    fields.elements.username.focus()
  }

  async function account(action, data) {
    const options = action === 'session' ? {cache:'no-store'} : {
      method:'POST',
      headers:{'Content-Type':'application/json','X-Detector':'account'},
      body: JSON.stringify(data || {})
    }
    const response = await fetch('/api/auth/' + action,options)
    if (!response.ok) {
      const body = await response.json().catch(() => ({}))
      throw Error(body.detail || 'Unable to reach account services. Try again.')
    }
    return response.json()
  }

  window.addEventListener('pageshow',event => {
    if (event.persisted) location.reload()
  })
  window.addEventListener('storage',event => {
    if (event.key === 'account-change') location.reload()
  })
  function refreshSession(url) {
    try {
      localStorage.setItem('account-change',String(Date.now()))
    } finally {
      location.replace(url)
    }
  }
  if (!fields) {
    const name = byId('account')
    account('session').then(user => {
      if (!user.username) return location.reload()
      name.textContent = user.username
      name.hidden = false
    }).catch(() => { name.hidden = true })
    byId('logout').onclick = async () => {
      try {
        await account('logout')
        refreshSession('/')
      } catch {
        name.hidden = false
        name.textContent = 'Logout failed. Retry.'
      }
    }
    return
  }
  byId('reveal').onclick = event => {
    const input = fields.elements.password
    const show = input.type === 'password'
    input.type = show ? 'text' : 'password'
    event.currentTarget.textContent = show ? 'Hide' : 'Show'
  }
  openForm('login')
  byId('switch').onclick = () => openForm(mode === 'signup' ? 'login' : 'signup')
  fields.onsubmit = async event => {
    event.preventDefault()
    const {username,password,confirmation} = fields.elements
    if (mode === 'signup' && password.value !== confirmation.value) {
      error.textContent = 'Passwords must match.'
      return
    }
    error.textContent = ''
    byId('continue').disabled = byId('switch').disabled = true
    byId('continue').textContent = 'Please wait…'
    try {
      await account(mode,{username:username.value,password:password.value})
      refreshSession('/' + location.search)
    } catch (failure) {
      error.textContent = failure.message
    } finally {
      byId('continue').disabled = byId('switch').disabled = false
      byId('continue').textContent = mode === 'signup' ? 'Create account' : 'Log in'
    }
  }
})()
