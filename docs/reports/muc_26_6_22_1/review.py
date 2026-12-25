"""Visual review decisions for the frozen set. Build a read-only, offline review."""
from scenes import *
by={int(r['a_id']):r for r in A}
def num(name):return int(name[1:-4])
def pair(a,b,decision,note,method='inner'):
    x,y=by[a],by[b]
    assert x['subset']!=y['subset'] and x['group']!=y['group']
    return dict(left=x['file'],right=y['file'],split1=x['subset'],split2=y['subset'],
        group1=x['group'],group2=y['group'],decision=decision,method=method,reason=note)
cases=[]
def add(a,b,note,decision='group',method='inner'):
    cases.append(pair(a,b,decision,note,method))
add(130,157,'Cùng dãy biển bánh mì, bún, đậu xanh và trà tắc, cây và xe máy. Khác góc và độ phóng đại.','group','visual')
add(528,529,'Cùng mặt tiền Hồng Lam, tủ điện, cây và mái che. Ảnh âm và ảnh có biển di động.','group','visual')
add(528,533,'Mặt tiền Hồng Lam, dãy nhà, tủ điện và góc nhìn tương ứng. Khác biển trên hè.','group','visual')
add(324,407,'Cụm Cơm cháo, Phở lươn, Hoa tươi, hàng cây và xe đỗ. Ô tô thay đổi.')
add(529,533,'Cửa hàng Hồng Lam, bố cục vỉa hè và cửa hàng liền kề. Có lật ngang.')
add(2034,2435,'Cùng dãy xe máy, sọt hoa quả, gạch hè, cây và ô dù, khác tỷ lệ khung.')
for b in (894,896):add(841,b,'Cùng cụm cửa hàng điện thoại, gốc cây, biển Apple, người mặc áo vàng và xe máy.')
add(839,1649,'Dãy xe máy cùng thứ tự, bàn ghế xanh và gốc cây khớp ở hai góc nhìn.')
add(2046,2148,'Cùng cụm biển LED của quán, hàng cây, đèn đường và tòa nhà, có lật ngang.')
add(54,1339,'Cây, vạch qua đường, cửa hàng trà, biển bún và dãy xe trùng bố cục.')
add(78,1341,'Biển dịch vụ, biển bún, biển trà sữa và xe máy cùng vị trí trên hè ướt.')
for a in (981,983):
    for b in (1073,1074,1076):add(a,b,'Cụm Quang Nhung, Chuyên ẩm thực, Đá sạch và gốc cây. Khác nhãn thời gian, cùng nền.')
for a in (1060,1062):add(a,1935,'Cùng biển Sữa Bỉm, biển 68A, quầy hàng và cây. Thay đổi ánh sáng.')
for b in (590,596):add(581,b,'Cùng nhà góc màu vàng, chữ POSTER, mái hiên và cửa sổ.')
for b in (249,239):add(226,b,'Biển Bò nướng, xe bán hàng, bàn kim loại, ghế xanh và mái hiên.')
for b in (1591,1593):add(1176,b,'Biển Bún bò Huế, cửa xếp, mái hiên, xe và vạch xanh cùng bố cục, khác sáng tối.')
add(852,2537,'Quán bia, cờ, menu, bàn ghế xanh, cây có dây và hai người đi bộ.')
add(407,2380,'Cụm Phở lươn, Cơm cháo và Hoa tươi cùng dưới tán cây.')
add(2038,2161,'Biển điện máy đỏ, biển kính xanh, lối lát gạch và hàng xe khớp.')
add(195,2540,'Biển Cơm tấm, biển đỏ trên cột, cây và cửa hàng tương ứng.')
for a,b in [(569,572),(557,569)]:add(a,b,'Góc phố Bia Phố Cổ, mái sọc, dây điện và nhà vàng cùng vị trí. Có thay đổi vật thể.')
add(94,110,'Cụm biển cơm và xe bên phải rất giống, phần đường và cầu khác. Cần truy nguồn.','review')
add(150,255,'Nhà góc và mái hiên có thể cùng nền, nội dung quán thay đổi. Cần truy nguồn.','review')
for a,b in [(511,2327),(1781,1859),(278,357)]:add(a,b,'Bố cục phố và công trình không đủ tương đồng. Không ghép chỉ vì chữ hoặc hình chữ nhật giống nhau.','skip')
inner={(num(r['left']),num(r['right'])) for r in rows(HERE/'inner.csv') if int(r['cross'])}
assert inner=={(num(r['left']),num(r['right'])) for r in cases if r['method']=='inner'}
save(HERE/'decisions.csv',cases)
# Connected components of existing source groups. Never overwrite the v15 assignment.
p={int(r['group']):int(r['group']) for r in A}
def find(i):
    while p[i]!=i:i=p[i]
    return i
for r in cases:
    if r['decision']=='group':
        i,j=sorted(find(int(r[k])) for k in ['group1','group2'])
        p[j]=i
gs=defaultdict(list)
for r in A:gs[find(int(r['group']))].append(r)
clusters=[]
for i,v in sorted(gs.items()):
    if len(set(r['subset'] for r in v))>1:
        clusters.append(dict(id=i,groups=' '.join(sorted(set(r['group'] for r in v))),
            **{s:' '.join(r['file'][:-4] for r in v if r['subset']==s) for s in ['train','valid','test']}))
save(HERE/'clusters.csv',clusters)
candidates=[]
def mark(i,lines,note):
    r=by[i]
    assert r['subset']!='test' and all(1<=k<=len(labels(r)) for k in lines)
    candidates.append(dict(file=r['file'],subset=r['subset'],group=r['group'],
        lines=' '.join(map(str,lines)),action='check_scope' if lines else 'check_missing',
        related_B=next((v['file'] for v in ALL if v['a_id']==str(i) and v['kind']=='B'),''),note=note))
for i in [1569,1573,1574]:mark(i,[],'Biển vàng Hớt tóc nam bên phải có khung ở A01571 dòng 2. Kiểm tra chân đế và mức khuất trước khi bổ sung.')
for i,k in [(1073,5),(1076,4)]:mark(i,[k],'Biển đỏ Quang Nhung treo phía trên biển thực phẩm. Đối chiếu A00981 và A01074.')
for i,k in [(1182,[6,7]),(1184,[4]),(1186,[1])]:mark(i,k,'Biển treo gần tán cây ở mép trên. Tách khỏi biển có chân ở dưới.')
for i in [1933,1935]:mark(i,[1,3] if i==1933 else [2,3],'Biển 68A và Sửa quạt điện ở trên cao gần cây hoặc kệ.')
for i in [1989,1991]:mark(i,[4,7] if i==1989 else [4,5],'Bảng ngang Ngọc Hà và biển sáng phía xa. Kiểm tra điểm tựa.')
mark(746,[3],'Biển phát sáng gắn cao sát mái.')
mark(1996,[3],'Biển xanh nhô ra từ tường bên trái.')
mark(1838,[4],'Biển Mẫn phía trên mái hiên. Giữ biển đứng dưới đất.')
for i,k in [(2457,4),(2459,4)]:mark(i,[k],'Biển Máy tính 0% phía trên biển khác. Xác định treo riêng hay dùng chung chân biển.')
save(HERE/'label_review.csv',candidates)
notes={528:'Tủ điện, chữ trên tường và cùng cảnh Hồng Lam với hai tập khác.',2526:'Poster SALE gắn tường, dưới biển vẫy.',2524:'Poster sát cửa, không thấy chân đứng.',2101:'Chữ trên xe bánh mì, không thấy biển rời.',2047:'Xe tải, tủ điện và bảng sửa xe đặt cao. Kiểm tra kiểu chân.',605:'Biển nhà thuốc gắn mặt tiền và dãy xe máy.',478:'Biển giao thông và tủ điện sát hè.',502:'Biển giao thông, chữ mô tả mẫu âm ở chân ảnh.',523:'Chữ mô tả mẫu âm ngay trên hình, nguy cơ mô hình học dấu hiệu phụ.',1788:'Pa nô bên cây, cần phân biệt biển gắn trụ.',1790:'Pa nô cạnh cây.',1792:'Pa nô cạnh cây.',1131:'Bảng đỏ cạnh cửa quán nướng. Kiểm tra gắn cột hay đứng độc lập.',1133:'Cùng quán nướng, xem lại vị trí bảng đỏ trên cột.',549:'Ô tô, xe tải nhìn từ cao.',2070:'Xe container dưới góc cao.',2334:'Đèn cửa hàng, biển gắn cao và xe trong cảnh đêm.',506:'Xe tải, trụ và lối vào kho.',572:'Góc phố có cùng nền với A00569.',169:'Ô tô, xe tải tại nút giao.'}
neg=[dict(file=r['file'],subset=r['subset'],group=r['group'],note=notes.get(int(r['a_id']),'Đã xem toàn cảnh ở dạng thu nhỏ.')) for r in A if r['boxes']=='0' and r['subset']!='test']
save(HERE/'negative_review.csv',neg)
result=dict(counts=dict(Counter(r['decision'] for r in cases)),cross_inner=len(inner),
    distinct_direct_A=len({r[k] for r in cases if r['decision']=='group' for k in ['left','right']}),
    components=len(clusters),groups_in_components=sum(len(c['groups'].split()) for c in clusters),
    affected_A={s:sum(len(c[s].split()) for c in clusters) for s in ('train','valid','test')},
    pair_split=dict(Counter('/'.join(sorted([r['split1'],r['split2']])) for r in cases if r['decision']=='group')),
    check_scope_A=sum(bool(r['lines']) for r in candidates),check_scope_boxes=sum(len(r['lines'].split()) for r in candidates),
    check_missing_A=sum(not r['lines'] for r in candidates),related_B=sum(bool(r['related_B']) for r in candidates),
    negatives_seen=len(neg),positive_initial=sum(int(r['boxes'])>0 for r in rows(HERE/'inspection.csv')),
    top_screen=len(rows(HERE/'screen_top.csv')),direction_cases=len(rows(HERE/'direction.csv')))
dump(HERE/'summary.json',result)
print(result)
