// Offline queue: a report made without network is kept in IndexedDB (photo included)
// and sent when the phone is back online.
const QUEUE_DB = 'flood-reports';
const QUEUE_STORE = 'queue';

function openQueue() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(QUEUE_DB, 1);
    req.onupgradeneeded = () => req.result.createObjectStore(QUEUE_STORE, { autoIncrement: true });
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

function txDone(tx) {
  return new Promise((resolve, reject) => { tx.oncomplete = resolve; tx.onerror = () => reject(tx.error); });
}

async function queueReport(formData) {
  const db = await openQueue();
  const tx = db.transaction(QUEUE_STORE, 'readwrite');
  tx.objectStore(QUEUE_STORE).add({ entries: [...formData.entries()], savedAt: Date.now() });  // File values are stored as-is
  await txDone(tx);
}

async function flushQueue() {
  const db = await openQueue();
  const items = await new Promise((resolve, reject) => {
    const out = [];
    const req = db.transaction(QUEUE_STORE).objectStore(QUEUE_STORE).openCursor();
    req.onsuccess = () => { const c = req.result; if (c) { out.push([c.key, c.value]); c.continue(); } else resolve(out); };
    req.onerror = () => reject(req.error);
  });
  let sent = 0;
  for (const [key, item] of items) {
    const fd = new FormData();
    item.entries.forEach(([k, v]) => (v instanceof Blob ? fd.append(k, v, v.name || 'photo.jpg') : fd.append(k, v)));
    let res;
    try {
      res = await fetch('/api/reports', { method: 'POST', body: fd });
    } catch (e) {
      break;  // still offline; try again later
    }
    if (res.status >= 500) continue;  // server problem; keep it for the next try
    if (res.ok) sent++;               // a 4xx means the server will never accept it, so it is dropped too
    const tx = db.transaction(QUEUE_STORE, 'readwrite');
    tx.objectStore(QUEUE_STORE).delete(key);
    await txDone(tx);
  }
  return sent;
}
