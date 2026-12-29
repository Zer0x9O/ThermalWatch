// Use textContent for driver strings. No device labels are interpreted as markup.
const state = document.querySelector('#state')
const devices = document.querySelector('#devices')
const stamp = document.querySelector('#stamp')
function node(tag, text) {
  const element = document.createElement(tag)
  element.textContent = text
  return element
}
function render(data) {
  // A successful request can still return an old sample if hardware polling has stalled.
  const age = Date.now() - Date.parse(data.timestamp)
  if (age > (data.interval * 2 + 3) * 1000) throw new Error('Stale sample')
  stamp.textContent = data.timestamp + ' · ' + data.interval + ' s interval'
  state.textContent = data.error ? 'UNAVAILABLE' : 'CONNECTED'
  state.className = data.error ? 'stale' : ''
  devices.replaceChildren()
  if (data.error) devices.append(node('p', data.error))
  for (const gpu of data.devices) {
    const card = document.createElement('article')
    card.append(node('h2', gpu.label + '  /  ' + gpu.name))
    if (gpu.error) card.append(node('p', gpu.error))
    const grid = document.createElement('section')
    // Keep the three summary cards ahead of the supporting counters.
    const keys = ['GPU temperature', 'Thermal margin', 'Power draw']
    const sorted = [...gpu.readings].sort((a,b) => Number(keys.includes(b.label))-Number(keys.includes(a.label)))
    for (const item of sorted) {
      const row = document.createElement('div')
      if (keys.includes(item.label)) row.classList.add('key')
      if (item.error) row.classList.add('missing')
      // Use the error field so a measured zero stays visible.
      const value = item.error ? 'Unavailable · ' + item.error : item.value + ' ' + item.unit
      row.append(node('span', item.label), node('strong', value))
      grid.append(row)
    }
    card.append(grid)
    devices.append(card)
  }
}
// ADR 0006: poll the shared snapshot. The browser never initiates a hardware scan.
async function refresh() {
  let delay = 1000
  try {
    const response = await fetch('sample', {signal: AbortSignal.timeout(4000)})
    if (!response.ok) throw new Error('No sample')
    const data = await response.json()
    render(data)
    delay = Math.min(2000, data.interval * 1000)
  } catch {
    // Never leave old temperatures on screen when the collector stops.
    devices.replaceChildren()
    state.textContent = 'NO LIVE DATA'
    state.className = 'stale'
    stamp.textContent = 'Waiting for a fresh sample. Check the terminal for errors.'
  }
  // Schedule the next poll after this request finishes to avoid overlapping responses.
  setTimeout(refresh, delay)
}
refresh()
