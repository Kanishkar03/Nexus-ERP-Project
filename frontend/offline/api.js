const base = ('') + '/api/v1';
export const getToken = () => sessionStorage.getItem('nexus.token') || '';
export const setToken = (value) => value ? sessionStorage.setItem('nexus.token', value) : sessionStorage.removeItem('nexus.token');
export async function request(path, method = 'GET', body) {
    const res = await fetch(base + path, { method, headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${getToken()}` }, body: body === undefined ? undefined : JSON.stringify(body) });
    if (!res.ok) {
        let message = `Request failed (${res.status})`;
        try {
            const j = await res.json();
            message = typeof j.detail === 'string' ? j.detail : Array.isArray(j.detail) ? j.detail.map((x) => `${x.loc.slice(1).join('.')}: ${x.msg}`).join('; ') : message;
        }
        catch { }
        if (res.status === 401 && path != '/auth/login') {
            setToken('');
            window.dispatchEvent(new Event('nexus:expired'));
        }
        throw new Error(message);
    }
    return res.json();
}
export async function downloadInvoice(id) { const r = await fetch(`${base}/invoices/${id}/pdf`, { headers: { Authorization: `Bearer ${getToken()}` } }); if (!r.ok)
    throw new Error('Could not download invoice'); saveBlob(await r.blob(), `INV-${id}.pdf`); }
export function saveBlob(blob, name) { const url = URL.createObjectURL(blob); const a = document.createElement('a'); a.href = url; a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000); }
