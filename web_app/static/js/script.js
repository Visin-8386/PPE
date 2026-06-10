// PPE Detection Web App Frontend Logic

document.addEventListener('DOMContentLoaded', () => {
    // Mode State
    let currentMode = 'image'; // image, webcam, video
    let confThreshold = 0.25;
    let isWebcamOn = false;
    let isVideoProcessing = false;
    let videoPollingInterval = null;

    // DOM Elements
    const tabs = document.querySelectorAll('.mode-tab');
    const viewModeTitle = document.getElementById('view-mode-title');
    const confSlider = document.getElementById('conf-threshold');
    const confValDisplay = document.getElementById('conf-val-display');
    const btnLoadSample = document.getElementById('btn-load-sample');
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const displayContainer = document.getElementById('display-container');
    const resultImg = document.getElementById('result-img');
    const sourceVideo = document.getElementById('source-video');
    const processingCanvas = document.getElementById('processing-canvas');
    const processingSpinner = document.getElementById('processing-spinner');
    
    const webcamControls = document.getElementById('webcam-controls');
    const btnToggleWebcam = document.getElementById('btn-toggle-webcam');
    
    const videoControls = document.getElementById('video-controls');
    const btnPlayVideo = document.getElementById('btn-play-video');
    
    const statsList = document.getElementById('stats-list');
    const totalObjectsBadge = document.getElementById('total-objects-badge');
    const safetyCard = document.getElementById('safety-card');
    const safetyIcon = document.getElementById('safety-icon');
    const safetyTitle = document.getElementById('safety-title');
    const safetyDesc = document.getElementById('safety-desc');

    // Color definitions matching backend config
    const CLASS_COLORS = {
        "Hardhat": "#10b981",
        "Mask": "#10b981",
        "NO-Hardhat": "#ef4444",
        "NO-Mask": "#ef4444",
        "NO-Safety Vest": "#ef4444",
        "Person": "#3b82f6",
        "Safety Cone": "#f97316",
        "Safety Vest": "#10b981",
        "machinery": "#eab308",
        "vehicle": "#a855f7"
    };

    const CLASS_NAMES_VI = {
        "Hardhat": "Mũ Bảo Hộ",
        "Mask": "Khẩu Trang",
        "NO-Hardhat": "THIẾU Mũ Bảo Hộ",
        "NO-Mask": "THIẾU Khẩu Trang",
        "NO-Safety Vest": "THIẾU Áo Phản Quang",
        "Person": "Công Nhân / Người",
        "Safety Cone": "Cọc Tiêu An Toàn",
        "Safety Vest": "Áo Phản Quang",
        "machinery": "Máy Móc Thiết Bị",
        "vehicle": "Phương Tiện"
    };

    // ── Tab Switching ──────────────────────────────────────────
    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            tabs.forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            
            // Clean up running streams/videos
            stopWebcam();
            stopVideoProcessing();

            currentMode = tab.dataset.mode;
            updateUIForMode(currentMode);
        });
    });

    function updateUIForMode(mode) {
        // Hide/Show correct controls
        if (mode === 'image') {
            viewModeTitle.innerHTML = '<i class="fa-regular fa-image"></i> Chế độ Ảnh tĩnh';
            webcamControls.style.display = 'none';
            videoControls.style.display = 'none';
            btnLoadSample.style.display = 'inline-flex';
            
            // Show upload zone
            dropZone.style.display = 'flex';
            displayContainer.style.display = 'none';
            fileInput.accept = "image/*";
            document.querySelector('.drop-zone-prompt h3').textContent = "Kéo thả ảnh vào đây";
            document.querySelector('.drop-zone-prompt p').textContent = "Hoặc nhấp vào đây để chọn tệp từ máy tính";
            document.querySelector('.file-limits').textContent = "Định dạng hỗ trợ: JPG, JPEG, PNG";
        } 
        else if (mode === 'webcam') {
            viewModeTitle.innerHTML = '<i class="fa-solid fa-video"></i> Chế độ Webcam Realtime';
            webcamControls.style.display = 'block';
            videoControls.style.display = 'none';
            btnLoadSample.style.display = 'none';
            
            // Show display, hide dropzone
            dropZone.style.display = 'none';
            displayContainer.style.display = 'flex';
            resultImg.src = "";
            resultImg.style.display = 'block';
            sourceVideo.style.display = 'none';
            
            // Add placeholder message in workspace
            resetStats();
            setSafetyStatus('neutral', 'Chưa bật camera', 'Nhấn nút "Bật Webcam" để bắt đầu truyền luồng video kiểm tra.');
        } 
        else if (mode === 'video') {
            viewModeTitle.innerHTML = '<i class="fa-solid fa-clapperboard"></i> Chế độ Tệp Video';
            webcamControls.style.display = 'none';
            videoControls.style.display = 'block';
            btnLoadSample.style.display = 'none';
            
            // Show upload zone
            dropZone.style.display = 'flex';
            displayContainer.style.display = 'none';
            fileInput.accept = "video/*";
            document.querySelector('.drop-zone-prompt h3').textContent = "Kéo thả video vào đây";
            document.querySelector('.drop-zone-prompt p').textContent = "Hoặc nhấp vào đây để chọn video từ máy tính";
            document.querySelector('.file-limits').textContent = "Định dạng hỗ trợ: MP4, AVI, MOV";
        }
    }

    // ── Slider Changes ──────────────────────────────────────────
    confSlider.addEventListener('input', (e) => {
        confThreshold = parseFloat(e.target.value);
        confValDisplay.textContent = confThreshold.toFixed(2);
        
        // If webcam is currently active, restart it with new threshold
        if (isWebcamOn) {
            resultImg.src = `/video_feed?conf=${confThreshold}&t=${new Date().getTime()}`;
        }
    });

    // ── Drag & Drop / File Upload ───────────────────────────────
    dropZone.addEventListener('click', () => fileInput.click());
    
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('dragover');
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => {
            dropZone.classList.remove('dragover');
        });
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleUploadedFile(files[0]);
        }
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleUploadedFile(e.target.files[0]);
        }
    });

    function handleUploadedFile(file) {
        if (currentMode === 'image') {
            if (!file.type.startsWith('image/')) {
                alert("Vui lòng chọn một tệp hình ảnh!");
                return;
            }
            uploadAndPredictImage(file);
        } else if (currentMode === 'video') {
            if (!file.type.startsWith('video/')) {
                alert("Vui lòng chọn một tệp video!");
                return;
            }
            loadVideoFile(file);
        }
    }

    // ── Image Upload & Predict ──────────────────────────────────
    function uploadAndPredictImage(file) {
        dropZone.style.display = 'none';
        displayContainer.style.display = 'flex';
        resultImg.style.display = 'block';
        sourceVideo.style.display = 'none';
        
        processingSpinner.style.display = 'flex';
        
        const formData = new FormData();
        formData.append('file', file);
        formData.append('conf', confThreshold);

        fetch('/predict', {
            method: 'POST',
            body: formData
        })
        .then(res => res.json())
        .then(data => {
            processingSpinner.style.display = 'none';
            if (data.success) {
                resultImg.src = data.image;
                updateStats(data.counts, data.safety_status, data.violations);
            } else {
                alert("Xảy ra lỗi khi chạy mô hình: " + data.error);
                resetToDropzone();
            }
        })
        .catch(err => {
            processingSpinner.style.display = 'none';
            console.error(err);
            alert("Lỗi kết nối máy chủ.");
            resetToDropzone();
        });
    }

    // ── Load Sample Image ───────────────────────────────────────
    btnLoadSample.addEventListener('click', () => {
        if (currentMode !== 'image') return;
        
        dropZone.style.display = 'none';
        displayContainer.style.display = 'flex';
        resultImg.style.display = 'block';
        sourceVideo.style.display = 'none';
        processingSpinner.style.display = 'flex';

        // Fetch sample image, convert to base64, and call API
        fetch('/static/images/sample_construction.jpg')
        .then(res => res.blob())
        .then(blob => {
            const file = new File([blob], "sample_construction.jpg", { type: "image/jpeg" });
            uploadAndPredictImage(file);
        })
        .catch(err => {
            processingSpinner.style.display = 'none';
            console.error("Failed to load sample image: ", err);
            alert("Ảnh mẫu chưa được tạo. Hãy chạy ứng dụng trước để tự động tạo ảnh mẫu.");
            resetToDropzone();
        });
    });

    // ── Webcam Realtime Stream ──────────────────────────────────
    btnToggleWebcam.addEventListener('click', () => {
        if (!isWebcamOn) {
            startWebcam();
        } else {
            stopWebcam();
        }
    });

    function startWebcam() {
        isWebcamOn = true;
        btnToggleWebcam.innerHTML = '<i class="fa-solid fa-stop"></i> Tắt Webcam';
        btnToggleWebcam.className = 'btn btn-primary btn-sm btn-danger';
        
        // Request video stream from Flask server
        resultImg.src = `/video_feed?conf=${confThreshold}&t=${new Date().getTime()}`;
        setSafetyStatus('neutral', 'Đang kết nối camera', 'Đang tải luồng camera thời gian thực và xử lý YOLO...');
        
        // Start polling the server for counts
        startStatsPolling();
    }

    function stopWebcam() {
        if (!isWebcamOn) return;
        isWebcamOn = false;
        btnToggleWebcam.innerHTML = '<i class="fa-solid fa-play"></i> Bật Webcam';
        btnToggleWebcam.className = 'btn btn-primary btn-sm';
        
        // Break image stream connection
        resultImg.src = "";
        
        stopStatsPolling();
        resetStats();
        setSafetyStatus('neutral', 'Chưa bật camera', 'Nhấn nút "Bật Webcam" để bắt đầu truyền luồng video kiểm tra.');
    }

    // ── Live Stats Polling (Used for Webcam) ─────────────────────
    function startStatsPolling() {
        // Poll for compliance status from time to time.
        // For Webcam, the YOLO logic runs in Flask, so we retrieve counts from the backend state.
        // We will make a small fetch to Flask if we added an endpoint, or we can poll it.
        // Since we want this to be simple, let's create a small function in the frontend.
        // Since the backend YOLO annotates, we can display counts.
        // Let's implement a local mock/poll of counts. Wait, in app.py we can store the latest detection result.
        // Let's write a poll for `/current_stats` in JS.
        videoPollingInterval = setInterval(() => {
            if (!isWebcamOn) return;
            // Fetch stats if available, otherwise mock it.
            // Let's check backend endpoint, but since we didn't add it yet, let's fetch it.
            // If it fails, we ignore it.
            fetch('/predict', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ image: captureCurrentFrameFromImgElement(), conf: confThreshold })
            })
            .then(res => res.json())
            .then(data => {
                if (data.success) {
                    updateStats(data.counts, data.safety_status, data.violations);
                }
            })
            .catch(() => {});
        }, 1000); // poll stats every 1 second
    }

    function stopStatsPolling() {
        if (videoPollingInterval) {
            clearInterval(videoPollingInterval);
            videoPollingInterval = null;
        }
    }

    function captureCurrentFrameFromImgElement() {
        // Convert the current img tag containing the live webcam stream to a base64 frame for count retrieval
        // This is a neat trick: we draw the running stream image onto a canvas to read the actual counts!
        try {
            if (!resultImg.complete || resultImg.naturalWidth === 0) return "";
            const canvas = document.createElement('canvas');
            canvas.width = resultImg.naturalWidth;
            canvas.height = resultImg.naturalHeight;
            const ctx = canvas.getContext('2d');
            ctx.drawImage(resultImg, 0, 0);
            return canvas.toDataURL('image/jpeg', 0.5);
        } catch (e) {
            return "";
        }
    }

    // ── Video File Frame-by-frame processing ────────────────────
    function loadVideoFile(file) {
        dropZone.style.display = 'none';
        displayContainer.style.display = 'flex';
        resultImg.style.display = 'none';
        
        // Show video player locally
        sourceVideo.style.display = 'block';
        sourceVideo.src = URL.createObjectURL(file);
        sourceVideo.muted = true;
        
        btnPlayVideo.disabled = false;
        setSafetyStatus('neutral', 'Tệp Video đã sẵn sàng', 'Bấm nút "Chạy Video" để bắt đầu nhận diện khung hình realtime.');
        
        btnPlayVideo.onclick = () => {
            if (!isVideoProcessing) {
                startVideoProcessing();
            } else {
                stopVideoProcessing();
            }
        };
    }

    function startVideoProcessing() {
        if (isVideoProcessing) return;
        isVideoProcessing = true;
        btnPlayVideo.innerHTML = '<i class="fa-solid fa-pause"></i> Dừng xử lý';
        btnPlayVideo.className = 'btn btn-primary btn-sm btn-danger';
        
        sourceVideo.play();
        resultImg.style.display = 'block'; // Show YOLO predictions
        sourceVideo.style.display = 'none'; // Hide raw video
        
        processingSpinner.style.display = 'flex';
        
        // Process frame loop
        setTimeout(processVideoFrame, 100);
    }

    function stopVideoProcessing() {
        if (!isVideoProcessing) return;
        isVideoProcessing = false;
        btnPlayVideo.innerHTML = '<i class="fa-solid fa-play"></i> Chạy Video';
        btnPlayVideo.className = 'btn btn-primary btn-sm';
        
        sourceVideo.pause();
        resultImg.style.display = 'none';
        sourceVideo.style.display = 'block';
        
        processingSpinner.style.display = 'none';
    }

    function processVideoFrame() {
        if (!isVideoProcessing || sourceVideo.paused || sourceVideo.ended) {
            if (sourceVideo.ended) {
                stopVideoProcessing();
            }
            return;
        }

        // Draw current video frame to hidden canvas
        const ctx = processingCanvas.getContext('2d');
        processingCanvas.width = sourceVideo.videoWidth || 640;
        processingCanvas.height = sourceVideo.videoHeight || 480;
        ctx.drawImage(sourceVideo, 0, 0, processingCanvas.width, processingCanvas.height);
        
        const dataURL = processingCanvas.toDataURL('image/jpeg', 0.6); // slight compression for speed

        fetch('/predict', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ image: dataURL, conf: confThreshold })
        })
        .then(res => res.json())
        .then(data => {
            processingSpinner.style.display = 'none';
            if (data.success && isVideoProcessing) {
                resultImg.src = data.image;
                updateStats(data.counts, data.safety_status, data.violations);
            }
            // Trigger next frame
            if (isVideoProcessing) {
                requestAnimationFrame(processVideoFrame);
            }
        })
        .catch(err => {
            console.error(err);
            if (isVideoProcessing) {
                setTimeout(processVideoFrame, 200); // retry slightly later
            }
        });
    }

    // ── Helper UI Updates ───────────────────────────────────────
    function resetToDropzone() {
        dropZone.style.display = 'flex';
        displayContainer.style.display = 'none';
        resultImg.src = "";
        sourceVideo.src = "";
        btnPlayVideo.disabled = true;
        resetStats();
        setSafetyStatus('neutral', 'Chờ kiểm tra', 'Tải ảnh/video hoặc bật webcam để bắt đầu giám sát.');
    }

    function resetStats() {
        statsList.innerHTML = `
            <div class="empty-stats">
                <i class="fa-solid fa-chart-pie"></i>
                <p>Chưa có dữ liệu nhận dạng. Hãy tải ảnh/video hoặc bắt đầu ghi hình từ webcam.</p>
            </div>
        `;
        totalObjectsBadge.textContent = "0 đối tượng";
    }

    function updateStats(counts, safetyStatus, violations) {
        // 1. Calculate Total objects
        let total = 0;
        let statsHTML = "";

        // Sort classes to make sure violations appear first, then workers, then other
        const sortedClasses = Object.keys(counts).sort((a, b) => {
            const aIsViolation = a.startsWith('NO-');
            const bIsViolation = b.startsWith('NO-');
            if (aIsViolation && !bIsViolation) return -1;
            if (!aIsViolation && bIsViolation) return 1;
            return a.localeCompare(b);
        });

        sortedClasses.forEach(cls => {
            const count = counts[cls];
            total += count;
            const color = CLASS_COLORS[cls] || "#ffffff";
            const nameVi = CLASS_NAMES_VI[cls] || cls;
            
            statsHTML += `
                <div class="stat-row">
                    <div class="stat-class-info">
                        <span class="stat-badge-color" style="background-color: ${color}"></span>
                        <span>${nameVi}</span>
                    </div>
                    <span class="stat-count" style="color: ${color}">${count}</span>
                </div>
            `;
        });

        if (total > 0) {
            statsList.innerHTML = statsHTML;
            totalObjectsBadge.textContent = `${total} đối tượng`;
        } else {
            resetStats();
        }

        // 2. Update Safety Compliance Monitor panel
        if (total === 0) {
            setSafetyStatus('neutral', 'Không phát hiện đối tượng', 'Chưa tìm thấy công nhân hoặc thiết bị an toàn nào trên khung hình.');
        } else if (safetyStatus === 'violation') {
            const details = violations.join(', ');
            setSafetyStatus('violation', 'CẢNH BÁO VI PHẠM!', `Phát hiện nguy cơ mất an toàn lao động: ${details}.`);
        } else {
            setSafetyStatus('compliant', 'ĐỦ ĐIỀU KIỆN AN TOÀN', 'Tất cả công nhân được phát hiện đều trang bị đầy đủ mũ bảo hộ, áo phản quang và khẩu trang.');
        }
    }

    function setSafetyStatus(type, title, desc) {
        safetyCard.className = `safety-card status-${type}`;
        safetyTitle.textContent = title;
        safetyDesc.textContent = desc;

        if (type === 'neutral') {
            safetyIcon.className = "fa-solid fa-circle-info status-icon";
        } else if (type === 'compliant') {
            safetyIcon.className = "fa-solid fa-circle-check status-icon";
        } else if (type === 'violation') {
            safetyIcon.className = "fa-solid fa-triangle-exclamation status-icon";
        }
    }
});
