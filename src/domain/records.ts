import type { Field, Item } from '../core/types'

export const fields: Field[] = [
  {"key": "stitches", "label": "样片有效针数", "type": "number", "unit": "针", "min": 1, "max": 300, "step": 1},
  {"key": "rows", "label": "样片有效行数", "type": "number", "unit": "行", "min": 1, "max": 500, "step": 1},
  {"key": "wBefore", "label": "洗前样片宽", "type": "number", "unit": "cm", "min": 1, "max": 100, "step": 0.1},
  {"key": "hBefore", "label": "洗前样片高", "type": "number", "unit": "cm", "min": 1, "max": 100, "step": 0.1},
  {"key": "wAfter", "label": "洗后样片宽", "type": "number", "unit": "cm", "min": 1, "max": 100, "step": 0.1},
  {"key": "hAfter", "label": "洗后样片高", "type": "number", "unit": "cm", "min": 1, "max": 100, "step": 0.1},
  {"key": "width", "label": "片宽基础目标", "type": "number", "unit": "cm", "min": 1, "max": 300, "step": 0.1},
  {"key": "height", "label": "片长基础目标", "type": "number", "unit": "cm", "min": 1, "max": 300, "step": 0.1},
  {"key": "repeat", "label": "横向花样倍数", "type": "number", "unit": "针", "min": 1, "max": 80, "step": 1},
  {"key": "rowRepeat", "label": "纵向花样倍数", "type": "number", "unit": "行", "min": 1, "max": 80, "step": 1},
  {"key": "edge", "label": "单边针数", "type": "number", "unit": "针", "min": 0, "max": 40, "step": 1},
]

export const seedRecords: Item[] = [
  {"id": "KN01", "name": "左前片", "group": "门襟", "values": {"stitches": 22, "rows": 29, "wBefore": 10.5, "hBefore": 10.8, "wAfter": 10.1, "hAfter": 10, "width": 20, "height": 37, "repeat": 6, "rowRepeat": 4, "edge": 2}, "note": "门襟起针与右前片同构。"},
  {"id": "KN02", "name": "右前片", "group": "门襟", "values": {"stitches": 22, "rows": 29, "wBefore": 10.5, "hBefore": 10.8, "wAfter": 10.1, "hAfter": 10, "width": 20, "height": 37, "repeat": 6, "rowRepeat": 4, "edge": 2}, "note": "右片另有钮眼，计算宽度包含固定边针。"},
  {"id": "KN03", "name": "后身片", "group": "主体", "values": {"stitches": 24, "rows": 32, "wBefore": 10.6, "hBefore": 10.8, "wAfter": 10.2, "hAfter": 10.1, "width": 39, "height": 38, "repeat": 8, "rowRepeat": 8, "edge": 1}, "note": "背部主花样按 8 针平移。"},
  {"id": "KN04", "name": "袖身裁片", "group": "袖子", "values": {"stitches": 25, "rows": 34, "wBefore": 10.7, "hBefore": 10.9, "wAfter": 10, "hAfter": 10.3, "width": 24, "height": 28, "repeat": 6, "rowRepeat": 5, "edge": 1}, "note": "两袖均使用同一裁片口径。"},
  {"id": "KN05", "name": "开衫口袋", "group": "附片", "values": {"stitches": 22, "rows": 30, "wBefore": 10.4, "hBefore": 10.9, "wAfter": 10.2, "hAfter": 10.4, "width": 12, "height": 13, "repeat": 4, "rowRepeat": 6, "edge": 1}, "note": "小片误差会直接影响对齐前片花纹。"},
  {"id": "KN06", "name": "护领短片", "group": "附片", "values": {"stitches": 25, "rows": 28, "wBefore": 10.2, "hBefore": 10.4, "wAfter": 10, "hAfter": 10.0, "width": 15, "height": 7, "repeat": 4, "rowRepeat": 4, "edge": 2}, "note": "单独检查纵向重复。"},
]
