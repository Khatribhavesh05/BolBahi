import assert from 'node:assert/strict'
import { test } from 'node:test'
import { telHref, validNumber } from '../src/voice/contacts.js'

test('a family number is accepted with spaces, dashes or a plus sign', () => {
  assert.ok(validNumber('98765 43210'))
  assert.ok(validNumber('+91-98765-43210'))
  assert.ok(validNumber('(033) 2345 6789'))
})

test('too short or letters are refused', () => {
  assert.equal(validNumber('12345'), false)
  assert.equal(validNumber('mummy'), false)
  assert.equal(validNumber(''), false)
})

test('the call link keeps only digits and a leading plus', () => {
  assert.equal(telHref('+91 98765-43210'), 'tel:+919876543210')
  assert.equal(telHref('112'), 'tel:112')
})
