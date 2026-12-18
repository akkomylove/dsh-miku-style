/**
 * @capability mascot
 * @features mascot
 * @risk Miku's idle variations and waiting pose stop being reachable from the shipped pack.
 */
import { expect, test } from 'vitest'
import { mikuPackActions as actions, mikuPackMappings as mappings } from '../../fixtures/miku-pack'

test('every shipped Miku action has a scene and the idle and waiting pools use the quiet extras', () => {
  const used = new Set(Object.values(mappings).flat())
  expect(actions.filter(id => !used.has(id))).toEqual([])
  expect(mappings.extra).toEqual(['idle-hum', 'idle-look', 'walk'])
  expect(mappings.waiting).toEqual(['idle-look'])
  expect(mappings.thinking).toEqual(['thinking'])
  expect(mappings.typing).toEqual(['working'])
})
