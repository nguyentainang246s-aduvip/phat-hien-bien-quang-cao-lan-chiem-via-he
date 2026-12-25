# Images with at least one remaining high score. Do not auto-label these proposals.
NOTES={}
def note(ids,flag,reason):
 for i in ids:
  assert i not in NOTES
  NOTES[i]=(flag,reason)
note([13,41,68,73,240,324,402,441,445,495,1647,1842,2047,2075,2143],'keep','Gợi ý nằm cao, trên cột, mặt tiền hoặc sát mái. Không đủ căn cứ là biển đứng trên hè.')
note([333,533,1901,2067,2096],'keep','Vật nền hoặc khung trống. Giữ làm ví dụ phân biệt, không thêm biển.')
note([2251,2254],'scope','Phần chữ sát quầy trái cây. Cần thống nhất có tính tấm ốp liền quầy hay chỉ biển rời.')
note([1821,1823],'scope','Bảng chữ sát cửa và cột, bị khuất bởi bảng khác. Kiểm tra điểm tựa trước khi tính là biển rời.')
note([1675,633],'scope','Biển bị cắt tại mép ảnh. Không xác định rõ điểm tựa.')
note([1120],'scope','Ô sáng chồng lên nóc xe. Chưa xác định nằm sau xe hay gắn trên xe.')
note([51,142,275,276,286,289,305,657,662,756,1026,2065,2072],'scope','Vùng xa, chói hoặc bị che. Kiểm tra đây có phải một biển đứng riêng hay không.')

