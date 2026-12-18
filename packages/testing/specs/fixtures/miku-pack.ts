import actionsRaw from '../../../../miku-pack/actions.json?raw'
import mappingsRaw from '../../../../miku-pack/mappings.json?raw'

export const mikuPackActions = (JSON.parse(actionsRaw) as { animations: { id: string }[] }).animations.map(action => action.id)
export const mikuPackMappings = JSON.parse(mappingsRaw) as Record<string, string[]>
