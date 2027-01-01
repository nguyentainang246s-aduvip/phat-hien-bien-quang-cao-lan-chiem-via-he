// Bảng hồ sơ dùng API hiện có. CSS và JS được nhúng cục bộ từ player_html.
const byId = id => document.getElementById(id);
const caseGrid = byId('violations-grid');
const dateFilter = byId('case-date');
const sourceFilter = byId('case-source');
function filterSource() {
    visibleCount = pageSize;
    renderCases();
}
const caseSearch = byId('case-search');
const statuses = {
    all: ['Tất cả', 'layer-group'],
    pending: ['Chờ duyệt', 'clock'],
    confirmed: ['Đã xác nhận', 'circle-check'],
    dismissed: ['Đã bác bỏ', 'ban'],
    resolved: ['Đã xử lý', 'check-double']
};
let selectedStatus = 'all';
let caseList = [];
let matchingTotal = 0;
let activeRequest = null;
const pageSize = 12;
let visibleCount = pageSize;

byId('case-statuses').innerHTML = Object.entries(statuses).map(([status, [label, icon]]) => `
    <button class="case-filter state-${status}" data-status="${status}" aria-pressed="${status === selectedStatus}">
        <i class="fa-solid fa-${icon}"></i><span>${label}</span><strong>–</strong>
    </button>`).join('');

function selectStatus(status) {
    selectedStatus = status;
    for (const button of document.querySelectorAll('.case-filter')) {
        button.setAttribute('aria-pressed', button.dataset.status === status);
    }
}

byId('case-statuses').addEventListener('click', event => {
    const button = event.target.closest('button');
    if (!button) return;
    selectStatus(button.dataset.status);
    loadData();
});

function resetReview(status = 'all') {
    selectStatus(status);
    caseSearch.value = '';
    sourceFilter.value = '';
    dateFilter.value = 'all';
    switchMainTab('violations');
}

function renderDates(dates, selected) {
    const options = dates.map(({date, count}) => new Option(`${displayDate(date)} (${count})`, date));
    if (selected !== 'all' && !dates.some(d => d.date === selected)) {
        options.push(new Option(displayDate(selected), selected));
    }
    dateFilter.replaceChildren(new Option('Tất cả các ngày', 'all'), ...options);
    dateFilter.value = selected;
}

function displayDate(date) {
    return date.split('-').reverse().join('/');
}

async function fetchReview(url, signal) {
    const res = await fetch(url, {signal, cache: 'no-store'});
    if (!res.ok) throw new Error('Không tải được dữ liệu');
    return res.json();
}

async function loadData() {
    // Một lần đổi bộ lọc thay thế toàn bộ yêu cầu trước, kể cả khi phản hồi về muộn.
    if (activeRequest) activeRequest.abort();
    const request = new AbortController();
    activeRequest = request;
    const timer = setTimeout(() => request.abort(), 15000);
    const date = dateFilter.value;
    const params = new URLSearchParams({date});
    if (selectedStatus !== 'all') params.set('status', selectedStatus);
    caseGrid.setAttribute('aria-busy', 'true');
    byId('case-count').textContent = 'Đang tải hồ sơ…';
    byId('refresh-cases').disabled = true;
    byId('more-cases').hidden = true;
    caseGrid.inert = true;
    try {
        const [dates, stats, records] = await Promise.all([
            fetchReview('/api/dates', request.signal),
            fetchReview('/api/stats?date=' + encodeURIComponent(date), request.signal),
            fetchReview('/api/violations?' + params, request.signal)
        ]);
        if (activeRequest !== request) return;
        renderDates(dates, date);
        const counts = {...stats.violations_by_status, all: stats.total_violations};
        document.querySelectorAll('.case-filter').forEach(button => {
            button.querySelector('strong').textContent = counts[button.dataset.status] || 0;
        });
        matchingTotal = counts[selectedStatus] || 0;
        caseList = records;
        const previous = sourceFilter.value;
        const sources = [...new Set(records.map(r => r.camera_id).filter(Boolean))].sort();
        sourceFilter.replaceChildren(new Option('Tất cả nguồn', ''), ...sources.map(s => new Option(s, s)));
        if (sources.includes(previous)) sourceFilter.value = previous;
        visibleCount = pageSize;
        renderCases();
        byId('last-update').textContent = 'Cập nhật ' + new Date().toLocaleTimeString('vi-VN');
    } catch (error) {
        if (activeRequest !== request) return;
        caseList = [];
        document.querySelectorAll('.case-filter strong').forEach(el => el.textContent = '–');
        byId('last-update').textContent = '';
        byId('case-count').textContent = 'Lỗi tải dữ liệu';
        caseGrid.innerHTML = '<div class="no-cases" role="alert">Không tải được hồ sơ. Kiểm tra kết nối và <button class="link-button" onclick="loadData()">thử lại</button>.</div>';
    } finally {
        clearTimeout(timer);
        if (activeRequest === request) {
            activeRequest = null;
            caseGrid.inert = false;
            caseGrid.setAttribute('aria-busy', 'false');
            byId('refresh-cases').disabled = false;
        }
    }
}

caseSearch.addEventListener('input', () => {
    visibleCount = pageSize;
    if (!activeRequest && byId('last-update').textContent) renderCases();
});
byId('more-cases').onclick = () => {
    visibleCount += pageSize;
    renderCases();
};

function renderCases() {
    const query = caseSearch.value.trim().toLowerCase();
    const filtered = caseList.filter(v => {
        if (sourceFilter.value && sourceFilter.value !== v.camera_id) return false;
        if (query.startsWith('#')) return '#' + v.id === query;
        return [v.id, v.camera_id, 'track #' + v.track_id, 'track ' + v.track_id]
            .some(value => String(value).toLowerCase().includes(query));
    });
    const shown = filtered.slice(0, visibleCount);
    byId('clear-search').hidden = !query && !sourceFilter.value && selectedStatus === 'all' && dateFilter.value === 'all';
    byId('case-count').textContent = `Hiển thị ${shown.length}/${filtered.length} hồ sơ`;
    if (caseList.length < matchingTotal) {
        byId('case-count').textContent += ` · Chỉ tìm trong ${caseList.length}/${matchingTotal} hồ sơ mới nhất. Hãy lọc ngày.`;
    }
    byId('more-cases').hidden = shown.length === filtered.length;
    caseGrid.innerHTML = shown.map(renderCardHtml).join('') ||
        '<div class="no-cases">Không có hồ sơ phù hợp với bộ lọc hiện tại.</div>';
}

function reviewActions(status) {
/*accounts*/
    const role = currentUser?.role;
    if (!role) return '<span>Chỉ xem · <button class="link-button" onclick="openLoginModal()">Đăng nhập để duyệt</button></span>';
    if (role === 'admin') return '<span>Quản trị viên chỉ được xem hồ sơ.</span>';
    if (!['officer', 'supervisor'].includes(role)) return '';
/*/accounts*/
    if (status === 'pending' || status === 'confirmed') {
        const pending = status === 'pending';
        return `<button class="control primary" data-action="${pending ? 'confirmed' : 'resolved'}">
            <i class="fa-solid fa-check"></i>${pending ? 'Xác nhận' : 'Đánh dấu đã xử lý'}</button>
            <button class="control reject" data-action="dismissed"><i class="fa-solid fa-xmark"></i>Bác bỏ</button>`;
    }
/*accounts*/
    if (role !== 'supervisor') return '<span>Chỉ đội trưởng được mở lại hồ sơ.</span>';
/*/accounts*/
    return `<button class="control" data-action="${status === 'resolved' ? 'confirmed' : 'pending'}">
        <i class="fa-solid fa-rotate-left"></i>Mở lại hồ sơ</button>`;
}

function metric(label, value) {
    const number = Number.isFinite(value) ? Math.min(100, Math.max(0, value)) : null;
    return `<div class="metric">${label}<b>${number === null ? '–' : +number.toFixed(1) + '%'}</b>
        <div><span style="width:${number || 0}%"></span></div></div>`;
}

function renderCardHtml(v) {
    const status = v.status || 'pending';
    const id = Number(v.id);
    const full = escapeHtml(normImgUrl(v.full_image_path));
    const crop = escapeHtml(normImgUrl(v.crop_image_path));
    const [date, time] = (v.timestamp || '').split(/[ T]/);
    const stamp = [time, displayDate(date)].filter(Boolean).join(' · ');
    const audit = v.reviewed_by || v.dismiss_reason ? `
        <div class="case-audit">${v.dismiss_reason ? 'Lý do bác bỏ · ' + escapeHtml(v.dismiss_reason) + '<br>' : ''}
            ${escapeHtml(v.reviewed_by)} · ${escapeHtml(v.reviewed_at)}</div>` : '';
    return `<article class="violation-card state-${escapeHtml(status)}" data-id="${id}">
        <div class="case-image">
            <button data-action="full" aria-label="Phóng to ảnh hồ sơ #${id}" ${full ? '' : 'disabled'}>
                ${full ? `<img src="${full}" loading="lazy" alt="Ảnh bằng chứng #${id}">` : 'Thiếu ảnh bằng chứng'}
            </button>
            <span class="state-tag">${escapeHtml(statuses[status]?.[0] || status)}</span>
            ${crop ? `<button class="crop" data-action="crop" aria-label="Xem vùng biển hiệu #${id}"><img src="${crop}" loading="lazy" alt="Ảnh cắt"></button>` : ''}
        </div>
        <div class="case-body">
            <div class="case-title"><h2>Hồ sơ #${id}</h2><time>${escapeHtml(stamp)}</time></div>
            <div class="case-source"><i class="fa-solid fa-video"></i>${escapeHtml(v.camera_id)} · Track #${escapeHtml(v.track_id)}</div>
            <details class="case-details"><summary>Chi tiết và minh chứng</summary><div class="case-metrics">
                ${metric('Độ tin cậy AI', v.confidence == null ? NaN : v.confidence * 100)}
                ${metric('Giao với ROI', v.overlap_pct)}
            </div>
            <div class="case-proof">
                <button data-action="compare" ${v.raw_image_path && full ? '' : 'disabled'}><i class="fa-solid fa-images"></i>${v.raw_image_path && full ? 'So ảnh gốc' : 'Thiếu ảnh đối chiếu'}</button>
                <button data-action="verify" title="Đối chiếu SHA-256 của từng ảnh đã lưu"><i class="fa-solid fa-shield-check"></i>Kiểm tra SHA-256</button>
            </div>
            <div class="integrity-badge" role="status" id="integrity-badge-${id}"></div>
            </details>
            <div class="case-actions">${reviewActions(status)}</div>
            ${v.supplements_id ? `<div class="case-audit">Bổ sung cho hồ sơ #${Number(v.supplements_id)}</div>` : ''}
            ${v.supplemented_by ? `<div class="case-audit">Có bằng chứng bổ sung tại hồ sơ #${Number(v.supplemented_by)}</div>` : ''}
            ${audit}
        </div>
    </article>`;
}

caseGrid.addEventListener('click', event => {
    const button = event.target.closest('[data-action]');
    if (!button) return;
    const record = caseList.find(v => v.id === Number(button.closest('article').dataset.id));
    if (!record) return;
    switch (button.dataset.action) {
        case 'full': return openModal(normImgUrl(record.full_image_path));
        case 'crop': return openModal(normImgUrl(record.crop_image_path));
        case 'verify': return verifyEvidenceIntegrity(record.id, button);
        case 'compare': return openCompareModal(normImgUrl(record.full_image_path),
            normImgUrl(record.raw_image_path), record.id, record.evidence_sha256);
        default: openReviewDialog(record, button.dataset.action);
    }
});

const reviewDialog = byId('reviewDialog');
const reviewForm = byId('review-form');
const reasonSelect = byId('dismiss-reason-select');
const reasonText = byId('dismiss-reason-custom');
let pendingReview = null;
let savingReview = false;

function openReviewDialog(record, target) {
    reviewForm.reset();
    pendingReview = {record, target};
    const dismiss = target === 'dismissed';
    const reopen = ['resolved', 'dismissed'].includes(record.status);
    const action = reopen ? 'Mở lại' : dismiss ? 'Bác bỏ' :
        target === 'resolved' ? 'Đánh dấu đã xử lý' : 'Xác nhận';
    byId('decision-title').textContent = `${action} hồ sơ #${record.id}?`;
    byId('decision-summary').textContent = `${record.camera_id} · Track #${record.track_id} · ${statuses[record.status][0]} → ${statuses[target][0]}`;
    byId('decision-actor').textContent = 'Người thực hiện · ' + currentUser.full_name;
    byId('decision-error').textContent = '';
    byId('decision-reason').hidden = !dismiss;
    reasonSelect.required = dismiss;
    byId('custom-reason-group').hidden = true;
    byId('decision-submit').classList.toggle('danger', dismiss);
    byId('decision-submit').textContent = action;
    reviewDialog.showModal();
    if (dismiss) reasonSelect.focus();
}

reasonSelect.onchange = () => {
    byId('custom-reason-group').hidden = reasonSelect.value !== 'other';
    if (reasonSelect.value === 'other') reasonText.focus();
};

byId('decision-cancel').onclick = () => reviewDialog.close();
reviewDialog.oncancel = event => { if (savingReview) event.preventDefault(); };
reviewDialog.onclose = () => {
    pendingReview = null;
    reviewForm.reset();
};

reviewForm.onsubmit = async event => {
    event.preventDefault();
    if (savingReview || !pendingReview) return;
    const {record, target} = pendingReview;
    const reason = reasonSelect.value === 'other' ? reasonText.value.trim() : reasonSelect.value;
    const error = byId('decision-error');
    if (target === 'dismissed' && !reason) {
        error.textContent = 'Hãy nhập lý do bác bỏ.';
        reasonText.focus();
        return;
    }
    error.textContent = '';
    savingReview = true;
    for (const field of reviewForm.elements) field.disabled = true;
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 15000);
    try {
        const response = await fetch(`/api/violations/${record.id}/status`, {
            method: 'POST', headers: getOfficerHeaders(), signal: controller.signal,
            body: JSON.stringify({status: target, expected_status: record.status, dismiss_reason: reason || null})
        });
        const result = await response.json().catch(() => ({}));
        if (!response.ok || !result.ok) {
            error.textContent = result.error || 'Chưa xác nhận được kết quả. Hãy làm mới hồ sơ trước khi thử lại.';
            if (response.status === 422) {
                const badge = byId(`integrity-badge-${record.id}`);
                if (badge) {
                    badge.classList.remove('ok', 'warn');
                    badge.classList.add('show', 'fail');
                    badge.textContent = error.textContent;
                }
            }
/*accounts*/
            if (response.status === 401) {
                clearSession();
                error.textContent = 'Phiên không còn hiệu lực. Hãy hủy thao tác và đăng nhập lại.';
            }
/*/accounts*/
            return;
        }
        reviewDialog.close();
        showToast(`Hồ sơ #${record.id} · ${statuses[target][0]}`);
        loadData();
    } catch {
        error.textContent = 'Mất kết nối. Hãy kiểm tra trạng thái hồ sơ trước khi gửi lại.';
    } finally {
        clearTimeout(timer);
        savingReview = false;
        for (const field of reviewForm.elements) field.disabled = false;
    }
};
