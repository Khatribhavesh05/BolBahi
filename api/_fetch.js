// Fetches a web page a user asked to have read. The address is untrusted: only public http(s)
// hosts are reached, every redirect is checked again, and the check is made on the address that
// is actually connected to, so a name that changes its answer cannot slip past it.
import { lookup as dnsLookup } from 'node:dns'
import http from 'node:http'
import https from 'node:https'
import { BlockList, isIP } from 'node:net'

const MAX_BYTES = 3_000_000
const MAX_REDIRECTS = 3
const TIMEOUT_MS = 10_000

const blocked = new BlockList()
for (const [address, bits] of [
  ['0.0.0.0', 8], ['10.0.0.0', 8], ['100.64.0.0', 10], ['127.0.0.0', 8], ['169.254.0.0', 16],
  ['172.16.0.0', 12], ['192.0.0.0', 24], ['192.0.2.0', 24], ['192.88.99.0', 24], ['192.168.0.0', 16],
  ['198.18.0.0', 15], ['198.51.100.0', 24], ['203.0.113.0', 24], ['224.0.0.0', 4], ['240.0.0.0', 4],
]) {
  blocked.addSubnet(address, bits, 'ipv4')
}
// IPv6: only global unicast, minus the ranges inside it that tunnel or document.
const global6 = new BlockList()
global6.addSubnet('2000::', 3, 'ipv6')
const blocked6 = new BlockList()
for (const [address, bits] of [['2001::', 23], ['2001:db8::', 32], ['2002::', 16], ['3fff::', 20]]) {
  blocked6.addSubnet(address, bits, 'ipv6')
}

export function isPublicAddress(address) {
  const family = isIP(address)
  if (family === 4) return !blocked.check(address, 'ipv4')
  if (family === 6) return global6.check(address, 'ipv6') && !blocked6.check(address, 'ipv6')
  return false
}

export class FetchError extends Error {}

export function checkUrl(raw) {
  let url
  try {
    url = new URL(raw)
  } catch {
    throw new FetchError('That is not a web address.')
  }
  const host = url.hostname.replace(/^\[|\]$/g, '')
  if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password || url.port) {
    throw new FetchError('Only ordinary http and https addresses can be read.')
  }
  if (isIP(host) && !isPublicAddress(host)) throw new FetchError('That address cannot be read.')
  return url
}

// Used by the connection itself.
function publicLookup(hostname, options, callback) {
  dnsLookup(hostname, { ...options, all: true }, (error, addresses) => {
    if (error) return callback(error)
    if (!addresses.length || !addresses.every((a) => isPublicAddress(a.address))) {
      return callback(new FetchError('That address cannot be read.'))
    }
    if (options.all) return callback(null, addresses)
    callback(null, addresses[0].address, addresses[0].family)
  })
}

function get(url, signal) {
  return new Promise((resolve, reject) => {
    const client = url.protocol === 'https:' ? https : http
    const request = client.get(
      url,
      {
        lookup: publicLookup,
        signal,
        agent: false,
        headers: {
          'User-Agent': 'DrishtiPath-Reader',
          Accept: 'text/html, text/plain, application/pdf',
          'Accept-Encoding': 'identity',
        },
      },
      (response) => {
        const { statusCode, headers } = response
        if (statusCode >= 300 && statusCode < 400 && headers.location) {
          response.destroy()
          return resolve({ redirect: headers.location })
        }
        if (statusCode !== 200) {
          response.destroy()
          return reject(new FetchError('The page could not be opened.'))
        }
        const parts = []
        let size = 0
        response.on('data', (part) => {
          size += part.length
          if (size > MAX_BYTES) return response.destroy(new FetchError('That page is too large.'))
          parts.push(part)
        })
        response.on('end', () => resolve({ body: Buffer.concat(parts), type: headers['content-type'] || '' }))
        response.on('error', reject)
      },
    )
    request.on('error', reject)
  })
}

/** Returns {body: Buffer, type: string}. Throws FetchError with a message the user may hear. */
export async function fetchPage(raw) {
  const signal = AbortSignal.timeout(TIMEOUT_MS)
  let url = checkUrl(raw)
  try {
    for (let hop = 0; hop <= MAX_REDIRECTS; hop++) {
      const answer = await get(url, signal)
      if (!answer.redirect) return answer
      url = checkUrl(new URL(answer.redirect, url).href)
    }
  } catch (error) {
    if (error instanceof FetchError) throw error
    throw new FetchError('The page could not be opened.')
  }
  throw new FetchError('The page redirects too many times.')
}
