import type { Finding, Item, Parameters, Result } from '../core/types'

const centimeters = (value: number) => `${Number(value.toFixed(2))} cm`
const delta = (value: number) => `${value > 0 ? '+' : ''}${centimeters(value)}`

function multiples(requested: number, repeat: number, roundUp: boolean): number {
  const ratio = (requested + 1e-10) / repeat
  return Math.max(1, roundUp ? Math.ceil((requested - 1e-10) / repeat) : Math.round(ratio))
}

export function evaluate(items: Item[], p: Parameters): Result {
  const washed = p.basis === '洗后回干'
  const roundUp = p.rounding === '宁多勿少'
  const ease = Number(p.ease)
  const tolerance = Number(p.tolerance)
  const findings: Finding[] = []
  const plot: Result['plot'] = { title: '整花尺寸与基础目标', unit: 'cm', variant: 'bars', marks: [] }
  if (!(Number.isFinite(ease + tolerance) && ease >= 0 && tolerance >= 0)) {
    return { headline: '请核对放码参数', summary: '横向余量和尺寸误差上限都须为非负数。', metrics: [], findings, plot }
  }

  let count = 0
  let checked = 0
  let rejected = 0
  let totals = 0
  let maximum = 0
  for (const item of items) {
    const x = item.values
    const swatchWidth = Number(washed ? x.wAfter : x.wBefore)
    const swatchHeight = Number(washed ? x.hAfter : x.hBefore)
    const stitches = Number(x.stitches)
    const rows = Number(x.rows)
    const repeat = Number(x.repeat)
    const rowRepeat = Number(x.rowRepeat)
    const edge = Number(x.edge)
    const targetWidth = Number(x.width) + ease
    const targetHeight = Number(x.height)
    const positive = [swatchWidth, swatchHeight, stitches, rows, repeat, rowRepeat, targetWidth, targetHeight]
    if (!positive.every(value => Number.isFinite(value) && value > 0)
        || ![stitches, rows, repeat, rowRepeat, edge].every(Number.isInteger) || edge < 0) {
      rejected++
      findings.push({ id: item.id, title: item.name, value: '量点无效', detail: '样片和目标尺寸须大于零，针数、行数和倍数按整数录入。', tone: 'warn' })
      continue
    }
    checked++
    const stitchGauge = stitches / swatchWidth
    const rowGauge = rows / swatchHeight
    const proposedStitches = multiples(targetWidth * stitchGauge - 2 * edge, repeat, roundUp) * repeat + 2 * edge
    const proposedRows = multiples(targetHeight * rowGauge, rowRepeat, roundUp) * rowRepeat
    const actualWidth = proposedStitches / stitchGauge
    const actualHeight = proposedRows / rowGauge
    const maxError = Math.max(Math.abs(actualWidth - targetWidth), Math.abs(actualHeight - targetHeight))
    const review = maxError - tolerance > 1e-9
    if (review) count++
    maximum = Math.max(maximum, maxError)
    totals += proposedStitches
    findings.push({
      id: item.id, title: item.name, value: `${proposedStitches} 针 × ${proposedRows} 行`,
      detail: `横向 ${stitchGauge.toFixed(2)} 针/cm，纵向 ${rowGauge.toFixed(2)} 行/cm。实织约 ${actualWidth.toFixed(2)} × ${actualHeight.toFixed(2)} cm，宽差 ${delta(actualWidth - targetWidth)}，长差 ${delta(actualHeight - targetHeight)}。`,
      tone: review ? 'warn' : 'good',
    })
    plot.marks.push(
      { label: item.name + '宽', value: actualWidth, limit: targetWidth, group: '横向' },
      { label: item.name + '长', value: actualHeight, limit: targetHeight, group: '纵向' },
    )
  }

  return {
    headline: !checked ? '等待有效样片' : count || rejected ? '裁片尺寸需复核' : '各片可按整花试织',
    summary: `采用${washed ? '洗后回干' : '洗前记录'}密度，按${roundUp ? '宁多勿少' : '最接近目标'}对齐花样。固定边针计入片宽再核对误差。`,
    metrics: [
      { label: '通过裁片', value: `${checked - count} / ${items.length}`, detail: `${rejected} 片量点无效` },
      { label: '最大号差', value: checked ? centimeters(maximum) : '—', detail: `允许误差 ${centimeters(tolerance)}` },
      { label: '记录起针总数', value: `${totals} 针`, detail: '各记录片按一种样片口径汇总' },
    ],
    findings,
    plot,
  }
}
