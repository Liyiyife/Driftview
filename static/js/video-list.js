(function () {
    const playerModalEl = document.getElementById('playerModal');
    const playerModal = playerModalEl ? new bootstrap.Modal(playerModalEl) : null;
    const playerSource = document.getElementById('playerSource');
    const playerVideo = document.getElementById('playerVideo');
    const playerImage = document.getElementById('playerImage');
    const playerTitle = document.querySelector('.js-player-title');

    function getCsrfToken() {
        const csrfInput = document.querySelector('input[name="csrfmiddlewaretoken"]');
        if (csrfInput) return csrfInput.value;
        const match = document.cookie.match(/csrftoken=([^;]+)/);
        return match ? match[1] : '';
    }

    function updatePortraitState(element, width, height) {
        if (!element) return;
        element.classList.toggle('is-portrait', width > 0 && height > width);
    }



    function updateManageCoverStates() {
        document.querySelectorAll('.user-video-card__cover--manage img').forEach(function (img) {
            const applyState = function () {
                const cover = img.closest('.user-video-card__cover--manage');
                if (!cover) return;
                const width = img.naturalWidth || img.width || 0;
                const height = img.naturalHeight || img.height || 0;
                const isPortrait = width > 0 && height > width * 1.08;
                cover.classList.toggle('is-portrait', isPortrait);
            };

            if (img.complete) {
                applyState();
            } else {
                img.addEventListener('load', applyState, { once: true });
            }
        });
    }

    function showVideo(url, title) {
        if (playerTitle) playerTitle.textContent = title;
        if (playerImage) {
            playerImage.classList.add('d-none');
            playerImage.classList.remove('is-portrait');
            playerImage.src = '';
        }
        if (playerSource) playerSource.src = url;
        if (playerVideo) {
            playerVideo.classList.remove('d-none');
            playerVideo.classList.remove('is-portrait');
            playerVideo.load();
        }
        if (playerModal) playerModal.show();
    }

    function showImage(url, title) {
        if (playerTitle) playerTitle.textContent = title;
        if (playerVideo) {
            playerVideo.pause();
            playerVideo.classList.add('d-none');
            playerVideo.classList.remove('is-portrait');
        }
        if (playerSource) playerSource.src = '';
        if (playerImage) {
            playerImage.classList.remove('is-portrait');
            playerImage.src = url;
            playerImage.classList.remove('d-none');
        }
        if (playerModal) playerModal.show();
    }

    if (playerVideo) {
        playerVideo.addEventListener('loadedmetadata', function () {
            updatePortraitState(playerVideo, playerVideo.videoWidth, playerVideo.videoHeight);
        });
    }

    if (playerImage) {
        playerImage.addEventListener('load', function () {
            updatePortraitState(playerImage, playerImage.naturalWidth, playerImage.naturalHeight);
        });
    }

    updateManageCoverStates();

    document.addEventListener('click', function (event) {
        const playButton = event.target.closest('.js-open-player');
        if (playButton) {
            const mediaId = playButton.dataset.videoId;
            const mediaUrl = playButton.dataset.mediaUrl || playButton.dataset.videoUrl;
            const mediaTitle = playButton.dataset.mediaTitle || playButton.dataset.videoTitle;
            const mediaType = playButton.dataset.mediaType || 'video';

            if (mediaType === 'image') {
                showImage(mediaUrl, mediaTitle);
                return;
            }

            fetch('/videos/play/', {
                method: 'POST',
                headers: {
                    'X-CSRFToken': getCsrfToken(),
                    'Content-Type': 'application/x-www-form-urlencoded',
                },
                body: new URLSearchParams({ video_id: mediaId }),
            }).then(() => showVideo(mediaUrl, mediaTitle));
        }

        const likeButton = event.target.closest('.js-like-button');
        if (likeButton) {
            const likeUrl = likeButton.dataset.likeUrl;
            fetch(likeUrl, {
                method: 'POST',
                headers: { 'X-CSRFToken': getCsrfToken() },
            })
                .then(response => response.json())
                .then(data => {
                    if (typeof data.like_count !== 'undefined') {
                        const card = likeButton.closest('.video-card');
                        const countEl = card ? card.querySelector('[id^="like-count-"]') : null;
                        if (countEl) countEl.textContent = data.like_count;
                    }
                    likeButton.textContent = data.liked ? 'Liked' : 'Like';
                });
        }
    });

    if (playerModalEl) {
        playerModalEl.addEventListener('hidden.bs.modal', function () {
            if (playerVideo) {
                playerVideo.pause();
                playerVideo.currentTime = 0;
                playerVideo.classList.remove('d-none');
                playerVideo.classList.remove('is-portrait');
            }
            if (playerSource) playerSource.src = '';
            if (playerImage) {
                playerImage.src = '';
                playerImage.classList.add('d-none');
                playerImage.classList.remove('is-portrait');
            }
        });
    }
})();
