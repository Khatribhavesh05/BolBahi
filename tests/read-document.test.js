// The reading API: what it accepts, what it refuses, and what it never fetches.
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { FetchError, checkUrl, fetchPage, isPublicAddress } from '../api/_fetch.js'
import handler, { MAX_CHARS, articleText, guessType, imageType, readDocument } from '../api/read-document.js'

delete process.env.ANTHROPIC_API_KEY

// A one page PDF with the words given.
function pdf(words) {
  const stream = `BT /F1 12 Tf 20 100 Td (${words}) Tj ET`
  const objects = [
    '<< /Type /Catalog /Pages 2 0 R >>',
    '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
    '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 200] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>',
    `<< /Length ${stream.length} >>\nstream\n${stream}\nendstream`,
    '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
  ]
  let out = '%PDF-1.4\n'
  const offsets = objects.map((body, i) => {
    const at = out.length
    out += `${i + 1} 0 obj\n${body}\nendobj\n`
    return at
  })
  const xref = out.length
  out += `xref\n0 6\n0000000000 65535 f \n${offsets.map((o) => `${String(o).padStart(10, '0')} 00000 n \n`).join('')}`
  out += `trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF`
  return Buffer.from(out, 'latin1').toString('base64')
}

test('pasted text is tidied, typed and returned', async () => {
  const result = await readDocument('text', '  Electricity bill.\r\n\r\n\r\nAmount due:   Rs. 500  ')
  assert.deepEqual(result, { text: 'Electricity bill.\n\nAmount due: Rs. 500', docType: 'bill', truncated: false })
})

test('long text is cut and marked', async () => {
  const result = await readDocument('text', 'word '.repeat(MAX_CHARS))
  assert.equal(result.text.length <= MAX_CHARS, true)
  assert.equal(result.truncated, true)
})

test('text with no words is unclear', async () => {
  const result = await readDocument('text', ' ... \n ')
  assert.equal(result.unclear, true)
})

test('a medicine label is recognised without a model', () => {
  assert.equal(guessType('Paracetamol Tablets IP 500 mg Mfg 01/26 Exp 12/27'), 'medicine')
  assert.notEqual(guessType('Please send 500 ml of milk'), 'medicine')
})

test('words are extracted from a PDF', async () => {
  const result = await readDocument('pdf', pdf('Dear Sir, your invoice total is 240'))
  assert.match(result.text, /invoice total is 240/)
  assert.equal(result.docType, 'bill')
})

test('a PDF with no words asks for a photo', async () => {
  assert.match((await readDocument('pdf', pdf(''))).message, /photo/)
})

test('a file that is not what it says is refused', async () => {
  const junk = Buffer.from('hello').toString('base64')
  await assert.rejects(readDocument('pdf', junk), /not a PDF/)
  await assert.rejects(readDocument('image', junk), /Only JPEG/)
  await assert.rejects(readDocument('image', 'not base64!'), /could not be understood/)
  await assert.rejects(readDocument('image', Buffer.alloc(3_100_000).toString('base64')), /too large/)
  await assert.rejects(readDocument('fax', 'x'), /Unknown/)
})

test('a photo without a key says so', async () => {
  const jpeg = Buffer.from([0xff, 0xd8, 0xff, 0xe0]).toString('base64')
  assert.equal(imageType(Buffer.from(jpeg, 'base64')), 'image/jpeg')
  await assert.rejects(readDocument('image', jpeg), /Key not set/)
})

test('the article is kept and scripts are dropped', () => {
  const paragraph = '<p>The river rose after three days of rain, and the town opened its shelters early. </p>'
  const html = `<html><head><title>Rain</title><script>steal()</script></head><body><nav>Home Login</nav><article>${paragraph.repeat(6)}</article></body></html>`
  const text = articleText(html)
  assert.match(text, /river rose/)
  assert.doesNotMatch(text, /steal|Login/)
})

test('a fetched page is read', async () => {
  const fetcher = async (url) => {
    assert.equal(url, 'https://example.com/a')
    return { body: Buffer.from('Hello from the page'), type: 'text/plain' }
  }
  assert.equal((await readDocument('url', 'example.com/a', { fetcher })).text, 'Hello from the page')
})

test('private, local and special addresses are not public', () => {
  for (const address of ['127.0.0.1', '10.1.2.3', '192.168.1.1', '172.16.0.1', '169.254.169.254', '100.64.0.1', '0.0.0.0', '::1', '::', 'fe80::1', 'fd00::1', '::ffff:127.0.0.1', '64:ff9b::a00:1', '2002:7f00:1::']) {
    assert.equal(isPublicAddress(address), false, address)
  }
  assert.equal(isPublicAddress('8.8.8.8'), true)
  assert.equal(isPublicAddress('2606:4700::1111'), true)
})

test('unsafe web addresses are refused', async () => {
  for (const url of ['file:///etc/passwd', 'ftp://example.com', 'http://user:pw@example.com', 'http://example.com:22', 'http://127.0.0.1/', 'http://2130706433/', 'http://[::1]/', 'not a url']) {
    assert.throws(() => checkUrl(url), FetchError, url)
  }
  // a name that resolves to this machine is refused when connecting
  await assert.rejects(fetchPage('http://localhost/'), /cannot be read/)
})

test('the handler checks the origin', async () => {
  const res = { setHeader() {}, status(code) { this.code = code; return this }, json(body) { this.body = body } }
  await handler({ method: 'POST', headers: { host: 'a.example', origin: 'https://b.example' }, body: {} }, res)
  assert.equal(res.code, 403)
  await handler({ method: 'POST', headers: { host: 'a.example', origin: 'https://a.example' }, socket: {}, body: { kind: 'text', data: 'hi there' } }, res)
  assert.equal(res.body.text, 'hi there')
})
