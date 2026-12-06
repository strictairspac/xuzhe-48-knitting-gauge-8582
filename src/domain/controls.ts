import type { Field, Scenario } from '../core/types'

export const controls: Field[] = [
  {"key": "basis", "label": "尺寸依据", "type": "select", "options": ["洗后回干", "洗前记录"]},
  {"key": "rounding", "label": "对齐整花", "type": "select", "options": ["最接近", "宁多勿少"]},
  {"key": "ease", "label": "每片横向余量", "type": "number", "unit": "cm", "min": 0, "max": 50, "step": 0.1},
  {"key": "tolerance", "label": "尺寸误差上限", "type": "number", "unit": "cm", "min": 0, "max": 20, "step": 0.1},
]

export const scenarios: Scenario[] = [
  {"name": "洗后试织稿", "description": "用回干尺寸倒推整花，标准横向余量 1.1 cm。", "values": {"basis": "洗后回干", "rounding": "最接近", "ease": 1.1, "tolerance": 2.4}},
  {"name": "严格校稿", "description": "遵守销售稿严格误差，允许 0.4 cm，保留洗后口径。", "values": {"basis": "洗后回干", "rounding": "最接近", "ease": 1.1, "tolerance": 0.4}},
  {"name": "洗前向上取倍数", "description": "用洗前尺寸做备料估算，并让量化始终向上。", "values": {"basis": "洗前记录", "rounding": "宁多勿少", "ease": 2, "tolerance": 2.4}},
]
