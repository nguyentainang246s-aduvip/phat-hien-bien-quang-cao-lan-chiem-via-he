# Mục 23.5 · Sơ đồ thực thể – liên kết của cơ sở dữ liệu

**Hình 3.5** mô tả bốn bảng của ứng dụng tại phiên bản `fc57e79`. Sơ đồ giữ nguyên tên bảng, tên cột và kiểu dữ liệu mà SQLite khai báo. Các cột được sắp theo nhóm nghiệp vụ để dễ đọc. Các bảng nội bộ của SQLite được loại khỏi hình.

## 1. Cách đọc

[ĐÃ XÁC MINH TRONG CODE: src/database/db.py:119–237, configs/settings.yaml:108–109]

| Bảng | Số cột | Khóa và vai trò | Dẫn chứng |
|---|---:|---|---|
| `violations` | 26 | Khóa chính `id`. Lưu nguồn, vị trí biển, thời điểm, độ tin cậy, trạng thái xét duyệt, đường dẫn và mã băm ảnh. `supplements_id` có thể tham chiếu hồ sơ trước. | [Khai báo bảng](../../src/database/db.py#L131), [ghi hồ sơ](../../src/database/db.py#L275) |
| `users` | 7 | Khóa chính `id`, tên đăng nhập `username` duy nhất. Lưu thông tin tài khoản, vai trò, mã băm mật khẩu và trạng thái hoạt động. | [Bảng tài khoản](../../src/database/db.py#L195), [tạo tài khoản](../../src/database/db.py#L597) |
| `audit_logs` | 10 | Khóa chính `id`. Lưu thời gian, tác nhân, thao tác, đối tượng, nội dung và địa chỉ IP. Một số sự kiện do hệ thống ghi. | [Bảng nhật ký](../../src/database/db.py#L208), [ghi nhật ký](../../src/database/db.py#L644) |
| `roi_audit_pending` | 11 | Khóa chính `source_sha256`, mã thao tác `operation_id` duy nhất. Giữ thông tin về lần lưu ROI cần đối soát. | [Khai báo](../../src/database/db.py#L224), [ghi ý định lưu](../../src/dashboard/roi_audit.py#L74), [đối soát](../../src/dashboard/roi_audit.py#L17) |

PK là khóa chính, FK là khóa ngoại, UK biểu thị ràng buộc duy nhất ngoài khóa chính. Ký hiệu 0..1 nghĩa là có thể không có hoặc có một bản ghi tương ứng. Ký hiệu 0..* nghĩa là có thể có từ không đến nhiều bản ghi. Hai đầu của đường liên kết cho biết số bản ghi ở phía tương ứng. Các con số này mô tả khả năng liên kết, không phải số bản ghi đang lưu.

## 2. Bốn đường liên kết

| Cặp trường | Cách hiểu | Căn cứ |
|---|---|---|
| `violations.supplements_id` → `violations.id` | **Nét liền**. Khóa ngoại tự tham chiếu duy nhất. Hồ sơ bổ sung có thể chỉ đến một hồ sơ trước. Cột này không có ràng buộc duy nhất, nên ở cấp lược đồ một hồ sơ có thể được nhiều hồ sơ tham chiếu. Khi chống trùng, bộ ghi loại hồ sơ đã có bản bổ sung khỏi danh sách xét. | [Khai báo FK](../../src/database/db.py#L156), [tìm hồ sơ cần bổ sung](../../src/database/db.py#L355), [loại hồ sơ đã có bản bổ sung](../../src/database/db.py#L376) |
| `audit_logs.target_id` ⇢ `violations.id` | **Nét đứt**. Chỉ đối chiếu khi đối tượng là hồ sơ. Khi cập nhật trạng thái, đối tượng mang loại `violation` và mã dạng `#123` cho hồ sơ số 123. Khi tạo tài khoản, mã đối tượng lại là tên đăng nhập. Không nối trực tiếp hai cột bằng phép so sánh số cho mọi dòng nhật ký. | [Đổi trạng thái](../../src/database/db.py#L438), [tạo tài khoản](../../src/database/db.py#L623) |
| `audit_logs.username` ⇢ `users.username` | **Nét đứt**. Nhật ký lưu tên đăng nhập, họ tên và vai trò tại thời điểm thao tác. Tên tác nhân hệ thống có thể không có bản ghi tài khoản tương ứng. | [Tác nhân mặc định](../../src/database/db.py#L434), [ghi thông tin tác nhân](../../src/database/db.py#L661) |
| `roi_audit_pending.username` ⇢ `users.username` | **Nét đứt**. Bản ghi chờ chứa thông tin người lưu ROI. Tên đăng nhập có thể đối chiếu với bảng tài khoản. Không có FK đến bảng tài khoản. | [Dữ liệu thao tác](../../src/dashboard/roi_audit.py#L85) |

**Vì sao không nối thêm?** [Người duyệt trên web](../../src/dashboard/web_app.py#L5195) được lưu theo mẫu họ tên kèm tên đăng nhập, giới hạn 80 ký tự. Cột `reviewed_by` không chứa khóa số của tài khoản. Trường `camera_id` xác định nguồn, nhưng cơ sở dữ liệu này không có bảng camera. Ảnh nằm trên đĩa, [bộ ghi chuyển đường dẫn và mã băm](../../src/evidence/recorder.py#L60) vào SQLite. Khi hoàn tất đối soát ROI, ứng dụng có thể ghi nhật ký và xóa dòng chờ [trong cùng một giao dịch](../../src/dashboard/roi_audit.py#L17). Đó là quá trình xử lý, không có liên kết FK bền vững giữa hai bảng.

## 3. Đối chiếu thực tế

[SỐ LIỆU THỰC NGHIỆM: artifacts/runs/erd235/schema.json, artifacts/runs/erd235/verification.json]

Đọc [đường dẫn SQLite trong cấu hình](../../configs/settings.yaml#L108) bằng kết nối chỉ đọc rồi tạo cơ sở dữ liệu mới trong thư mục tạm bằng chính lớp [ViolationDatabase](../../src/database/db.py#L103). Việc kiểm tra chỉ thu thập thông tin cấu trúc và số tham chiếu sai. Không chép nội dung hồ sơ, mật khẩu hoặc nhật ký vào bộ sơ đồ.

| Nội dung | Kết quả đối chiếu |
|---|---|
| Tên và kiểu cột, thuộc tính bắt buộc theo khai báo, khóa chính, khóa ngoại và chỉ mục | Khớp giữa hai cơ sở dữ liệu. Có 4 bảng, 54 cột, 4 khóa chính, 2 ràng buộc UNIQUE ngoài khóa chính và 1 FK. |
| Chế độ nhật ký của tệp đang dùng | WAL |
| Kiểm tra bằng `PRAGMA foreign_key_check` trên tệp đang dùng | 0 tham chiếu sai tại thời điểm kiểm tra. Phép kiểm tra này chỉ xét FK được khai báo. |
| Thứ tự cột | Vị trí một số trường của `violations` khác nhau. Mã khởi tạo có [bước bổ sung cột còn thiếu](../../src/database/db.py#L163). |
| Giá trị mặc định của `violations.created_at` | Tệp đang dùng khai báo `CURRENT_TIMESTAMP`. Tệp tạo mới khai báo `datetime('now', 'localtime')`. Trường `timestamp` của sự kiện được truyền riêng [khi ghi hồ sơ](../../src/database/db.py#L294). |

### Kiểm tra hiệu lực của khóa ngoại

Trên **cơ sở dữ liệu tạm**, thử thêm một hồ sơ trỏ tới mã 999999 chưa tồn tại. Cả hai lần thử đều được hoàn tác.

| Kết nối thử nghiệm | Giá trị `PRAGMA foreign_keys` | Kết quả |
|---|---:|---|
| Tạo qua ứng dụng với thiết lập mặc định | 0 | Chấp nhận câu lệnh. Kiểm tra sau khi chèn phát hiện 1 tham chiếu sai. |
| Cùng kết nối, bật kiểm tra trước giao dịch | 1 | SQLite từ chối với lỗi `FOREIGN KEY constraint failed`. |

[RỦI RO VẬN HÀNH / CHƯA ĐO THỰC TẾ] [Hàm mở kết nối](../../src/database/db.py#L108) chưa bật kiểm tra FK tường minh. Nên kiểm tra dữ liệu hiện có trước khi áp dụng cho mọi kết nối và thêm kiểm thử từ chối tham chiếu không tồn tại. Khi so sánh mốc tạo hồ sơ giữa các máy, cần thống nhất cách ghi thời gian. Mục 23.5 chỉ ghi nhận các điểm này, không thay đổi cơ sở dữ liệu hoặc mã vận hành.

## 4. Năm câu hỏi khi bảo vệ

**1. Vì sao bốn bảng chỉ có một khóa ngoại?**

SQLite chỉ khai báo tham chiếu từ hồ sơ bổ sung đến hồ sơ trước. Tên người thao tác và mã đối tượng trong nhật ký được lưu dưới dạng văn bản. Ứng dụng diễn giải chúng theo loại sự kiện. Do đó hình dùng hai kiểu nét và giải thích ngay dưới bảng.

**2. Vì sao bản bổ sung dùng liên kết 0..* dù hệ thống cố gắng chỉ tạo một bản bổ sung?**

Lược đồ chỉ đặt chỉ mục thông thường lên `supplements_id`. Ứng dụng kiểm tra lại trong giao dịch ghi, bỏ qua hồ sơ đã được bổ sung. Đây là hai mức kiểm soát khác nhau. [Kiểm thử hai tiến trình ghi](../../tests/test_evidence_delivery.py#L160).

**3. Có khai báo FK thì SQLite có luôn chặn tham chiếu sai không?**

Cần kiểm tra thiết lập của từng kết nối. Thử nghiệm trên bản tạm cho thấy kết nối mặc định chấp nhận mã không tồn tại. Sau khi bật kiểm tra, SQLite từ chối. Tệp dự án tại thời điểm kiểm tra có 0 tham chiếu sai.

**4. Tại sao cần bảng chờ đối soát ROI?**

Tệp ROI và nhật ký nằm ở hai nơi lưu trữ. Nếu ứng dụng dừng sau khi thay tệp nhưng trước khi ghi xong nhật ký, bản ghi chờ giúp đối chiếu phiên bản cũ, mới và thực tế. Khi phiên bản không đổi, ứng dụng không ghi nhận sai rằng đã lưu thành công. [Kiểm thử phục hồi](../../tests/test_roi_source.py#L250).

**5. Nếu ghi nhật ký thất bại, trạng thái hồ sơ có thay đổi không?**

Ứng dụng cập nhật trạng thái và ghi nhật ký trên cùng kết nối, trong cùng giao dịch. Lỗi ghi nhật ký khiến giao dịch được hoàn tác. [Mã cập nhật](../../src/database/db.py#L405) và [kiểm thử hoàn tác](../../tests/test_dashboard_review.py#L318).

## 5. Tái lập kiểm tra

[SỐ LIỆU THỰC NGHIỆM: artifacts/runs/erd235/pytest.xml] Đã chạy các kiểm thử chọn lọc về SQLite, hồ sơ, xét duyệt, lưu ROI và phân quyền. Kết quả 177 đạt, 0 lỗi, 0 thất bại và 0 bỏ qua.

Chạy từ thư mục gốc dự án bằng PowerShell. Đoạn mã chỉ đọc tệp SQLite đang dùng. Mọi câu lệnh ghi trong phép thử tham chiếu đều chạy trên bản tạm riêng biệt.

```powershell
$py = '.venv-demo/Scripts/python.exe'
& $py -B -X utf8 -m pytest -q tests/test_database.py tests/test_evidence_delivery.py tests/test_dashboard_review.py tests/test_roi_source.py tests/test_audit_regressions.py::test_rbac_users_scrypt_auth_and_audit_logs --tb=short
@"
import sys,sqlite3,json
from pathlib import Path
from contextlib import closing
from tempfile import TemporaryDirectory
sys.path.insert(0,'src')
from database.db import ViolationDatabase
def metadata(c):
    data = {}
    for (t,) in c.execute("SELECT name FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"):
        assert t.isidentifier()
        data[t]=dict(columns=[list(r) for r in c.execute(f'PRAGMA table_info("{t}")')],
            indexes=sorted([[r[1],r[2],r[3],[a[2] for a in c.execute('PRAGMA index_info("'+r[1]+'")')]] for r in c.execute(f'PRAGMA index_list("{t}")')]),
            fk=[list(r) for r in c.execute(f'PRAGMA foreign_key_list("{t}")')])
    return data
with closing(sqlite3.connect(Path('data/surveillance.db').resolve().as_uri()+'?mode=ro',uri=True)) as c:
    c.execute('PRAGMA query_only=ON')
    live=metadata(c)
    result={'live_fk_issues':len(c.execute("PRAGMA foreign_key_check").fetchall()),'journal_mode':c.execute('PRAGMA journal_mode').fetchone()[0]}
with TemporaryDirectory() as t:
    temp=ViolationDatabase(t+'/new.db')
    with closing(temp.get_connection()) as c:
        fresh=metadata(c)
        sql="INSERT INTO violations (camera_id,track_id,timestamp,supplements_id) VALUES ('demo',1,'2026-01-01 00:00:00',999999)"
        for mode in ['default','enabled']:
            if mode=='enabled': c.execute('PRAGMA foreign_keys=ON')
            probe={'foreign_keys':c.execute('PRAGMA foreign_keys').fetchone()[0]}
            try:
                c.execute(sql)
                probe['insert']='accepted'
                probe['fk_issues']=len(c.execute('PRAGMA foreign_key_check').fetchall())
            except sqlite3.IntegrityError as error:
                probe['insert']=str(error)
            finally:
                c.rollback()
            result[mode]=probe
        assert c.execute('SELECT COUNT(*) FROM violations').fetchone()[0]==0
assert live.keys()==fresh.keys()
result['tables']={}
result['defaults_diff']=[]
for t in fresh:
    a,b=live[t],fresh[t]
    assert a['indexes']==b['indexes'] and a['fk']==b['fk']
    result['tables'][t]=len(a['columns'])
    def props(table):
        return {r[1]:(r[2],r[3],r[5]) for r in table['columns']}
    assert props(a)==props(b)
    for r in a['columns']:
        default=next(q[4] for q in b['columns'] if q[1]==r[1])
        if r[4]!=default:result['defaults_diff'].append([t,r[1],r[4],default])
print(json.dumps(result,ensure_ascii=False,indent=2))
"@ | & $py -B -X utf8 -
```

Mở [tệp Draw.io](ERD.drawio) để chỉnh sửa. [Tệp SVG](ERD.svg) giữ chữ dạng vectơ và [bản Word](Thuyet_minh_ERD.docx) có chú thích riêng. Các liên kết mã nguồn tính từ thư mục `So_do_khoi/23.5_ERD`.

