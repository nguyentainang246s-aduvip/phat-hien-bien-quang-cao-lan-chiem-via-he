// Chỉ nhận một tệp mỗi lần. Không ghi đè vùng đang vẽ.
const uploadPicker = byId('upload-video-file');
const uploadBoxes = document.querySelectorAll('.video-upload');
const uploadLimit = Number(uploadPicker.dataset.maxMib);
let pendingUpload = null;
let videoListVersion = 0;

function uploadStatus(message, {error = false, percent = null, filename = ''} = {}) {
    for (const box of uploadBoxes) {
        const status = box.querySelector('.upload-status');
        status.textContent = message;
        status.classList.toggle('is-error', error);
        const progress = box.querySelector('progress');
        progress.hidden = percent === null;
        progress.value = percent || 0;
        const open = box.querySelector('.upload-open');
        open.hidden = !filename;
        open.onclick = filename ? () => {
            if (!editingRoi) {
                selectedName = filename;
                toggleEditor();
                return;
            }
            byId('roi-video-search').value = '';
            filterRoiVideoList();
            selectVideo(filename);
        } : null;
    }
}

function setUploadBusy(request) {
    pendingUpload = request;
    for (const box of uploadBoxes) {
        box.querySelector('.upload-choose').disabled = !!request;
        box.querySelector('.upload-cancel').hidden = !request;
    }
}

function resetUpload() {
    const request = pendingUpload;
    setUploadBusy(null);
    if (request) request.abort();
    uploadPicker.value = '';
    uploadStatus('');
}

async function videoAdded(filename, user) {
    const version = ++videoListVersion;
    try {
        const response = await fetch('/api/roi/videos', {cache: 'no-store'});
        if (!response.ok) throw new Error();
        const videos = await response.json();
        if (user !== currentUser || version !== videoListVersion) return;
        const added = videos.find(v => v.filename === filename);
        if (!added) throw new Error();
        const ordered = [added, ...videos.filter(v => v !== added)];
        catalogLoaded = true;
        allVideosList = ordered;
        byId('roi-video-search').value = '';
        renderRoiCatalog();
        const openNow = activeView === 'eval' && editingRoi && !byId('tab-view-roi').inert && !hasRoiDraft();
        uploadStatus('Đã thêm ' + filename, {filename: openNow ? '' : filename});
        if (openNow) await selectVideo(filename);
    } catch {
        if (user === currentUser) uploadStatus('Đã lưu video. Hãy quét lại danh sách.', {error: true});
    }
}

uploadPicker.onchange = () => {
    const file = uploadPicker.files[0];
    uploadPicker.value = '';
    const user = currentUser;
    if (!file || pendingUpload) return;
    /*accounts*/
    if (user?.role !== 'admin') return;
    /*/accounts*/
    const fail = message => uploadStatus(message, {error: true});
    if (!file.name.toLowerCase().endsWith('.mp4')) return fail('Hãy chọn tệp MP4.');
    if (!file.size) return fail('Video trống. Hãy chọn tệp khác.');
    if (file.size > uploadLimit * 1024 * 1024) return fail('Video vượt quá ' + uploadLimit + ' MiB.');
    const key = file.name.normalize('NFC').toLowerCase();
    if (allVideosList.some(video => video.filename.normalize('NFC').toLowerCase() === key)) {
        return fail('Tên video đã tồn tại. Hãy đổi tên tệp trước khi thêm.');
    }
    const xhr = new XMLHttpRequest();
    xhr.open('POST', '/api/videos/upload?name=' + encodeURIComponent(file.name));
    xhr.responseType = 'json';
    xhr.upload.onprogress = event => {
        if (pendingUpload !== xhr || !event.lengthComputable) return;
        const percent = Math.floor(100 * event.loaded / event.total);
        uploadStatus(percent === 100 ? 'Đang kiểm tra video…' : 'Đang tải ' + percent + '%', {percent});
        if (percent === 100) for (const box of uploadBoxes) box.querySelector('.upload-cancel').hidden = true;
    };
    xhr.onload = async () => {
        if (pendingUpload !== xhr || sessionExpired(xhr, user) || user !== currentUser) return;
        try {
            if (xhr.status === 201 && xhr.response?.ok) {
                await videoAdded(xhr.response.filename, user);
            } else {
                fail(xhr.response?.error || 'Không thể thêm video. Hãy thử lại.');
            }
        } finally {
            if (pendingUpload === xhr) setUploadBusy(null);
        }
    };
    xhr.onerror = xhr.onabort = () => {
        if (pendingUpload !== xhr) return;
        setUploadBusy(null);
        fail('Tải lên bị gián đoạn. Kiểm tra danh sách rồi thử lại.');
    };
    setUploadBusy(xhr);
    uploadStatus('Đang tải ' + file.name, {percent: 0});
    xhr.send(file);
};
