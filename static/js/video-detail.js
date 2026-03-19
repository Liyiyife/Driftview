(function () {
    function getCsrfToken() {
        const input = document.querySelector('input[name="csrfmiddlewaretoken"]');
        if (input) return input.value;
        const match = document.cookie.match(/csrftoken=([^;]+)/);
        return match ? match[1] : '';
    }

    const likeButton = document.getElementById('detailLikeButton');
    if (likeButton) {
        likeButton.addEventListener('click', function () {
            fetch(likeButton.dataset.likeUrl, {
                method: 'POST',
                headers: { 'X-CSRFToken': getCsrfToken() },
            })
                .then(response => response.json())
                .then(data => {
                    const likeCount = document.getElementById('detail-like-count');
                    const likeLabel = document.getElementById('detailLikeLabel');
                    if (likeCount) likeCount.textContent = data.like_count;
                    if (likeLabel) likeLabel.textContent = data.liked ? 'Liked' : 'Like';
                    likeButton.classList.toggle('is-active', data.liked);
                });
        });
    }

    const shareButton = document.getElementById('shareButton');
    const shareModalEl = document.getElementById('shareModal');
    const shareQrImage = document.getElementById('shareQrImage');
    const shareModal = shareModalEl ? new bootstrap.Modal(shareModalEl) : null;

    function updateShareModalContent() {
        const shareUrl = window.location.href;
        if (shareQrImage) {
            shareQrImage.src = 'https://api.qrserver.com/v1/create-qr-code/?size=240x240&data=' + encodeURIComponent(shareUrl);
        }
    }

    if (shareButton && shareModal) {
        shareButton.addEventListener('click', function () {
            updateShareModalContent();
            shareModal.show();
        });
    }

    function getGapValue(style) {
        return parseFloat(style.rowGap || style.gap || '0') || 0;
    }

    function outerHeight(el) {
        if (!el) return 0;
        const style = window.getComputedStyle(el);
        return Math.ceil(el.getBoundingClientRect().height + (parseFloat(style.marginTop || '0') || 0) + (parseFloat(style.marginBottom || '0') || 0));
    }

    function fitRecommendationSection(section, targetHeight) {
        if (!section) return;
        const heading = section.querySelector('.recommendation-card__heading');
        const list = section.querySelector('.recommendation-list--compact');
        if (!list) return;

        const emptyCard = list.querySelector('.recommendation-empty');
        const items = Array.from(list.querySelectorAll('.recommendation-item--card'));

        section.style.height = targetHeight + 'px';
        section.style.maxHeight = targetHeight + 'px';
        section.style.overflow = 'hidden';
        list.style.height = '';
        list.style.maxHeight = '';
        list.style.overflow = 'hidden';

        items.forEach((item) => {
            item.style.display = 'grid';
        });
        if (emptyCard) {
            emptyCard.style.display = 'block';
            emptyCard.style.maxHeight = '';
        }

        const sectionStyle = window.getComputedStyle(section);
        const headingStyle = heading ? window.getComputedStyle(heading) : null;
        const sectionPaddingTop = parseFloat(sectionStyle.paddingTop || '0') || 0;
        const sectionPaddingBottom = parseFloat(sectionStyle.paddingBottom || '0') || 0;
        const headingHeight = heading ? Math.ceil(heading.getBoundingClientRect().height) : 0;
        const headingMarginBottom = headingStyle ? (parseFloat(headingStyle.marginBottom || '0') || 0) : 0;
        const availableListHeight = Math.max(0, targetHeight - sectionPaddingTop - sectionPaddingBottom - headingHeight - headingMarginBottom);

        list.style.height = availableListHeight + 'px';
        list.style.maxHeight = availableListHeight + 'px';

        if (!items.length) {
            if (emptyCard) {
                emptyCard.style.maxHeight = Math.min(availableListHeight, 60) + 'px';
            }
            return;
        }

        if (emptyCard) emptyCard.style.display = 'none';

        const listStyle = window.getComputedStyle(list);
        const itemGap = getGapValue(listStyle);
        let used = 0;
        let visible = 0;

        items.forEach((item) => {
            item.style.display = 'grid';
            const itemHeight = Math.ceil(item.getBoundingClientRect().height);
            const nextUsed = used + (visible > 0 ? itemGap : 0) + itemHeight;
            if (nextUsed <= availableListHeight + 0.5) {
                used = nextUsed;
                visible += 1;
            } else {
                item.style.display = 'none';
            }
        });
    }

    function syncDetailColumns() {
        const main = document.querySelector('.detail-main');
        const side = document.querySelector('.detail-side');
        if (!main || !side) return;

        const recommendationCard = side.querySelector('.recommendation-card');
        const creatorSection = side.querySelector('.recommendation-card__section--creator');
        const relatedSection = side.querySelector('.recommendation-card__section--related');
        const uploader = side.querySelector('.uploader-card');

        side.style.height = '';
        side.style.maxHeight = '';
        if (recommendationCard) {
            recommendationCard.style.height = '';
            recommendationCard.style.maxHeight = '';
        }
        [creatorSection, relatedSection].forEach((section) => {
            if (!section) return;
            section.style.height = '';
            section.style.maxHeight = '';
            section.style.overflow = '';
            const list = section.querySelector('.recommendation-list--compact');
            if (list) {
                list.style.height = '';
                list.style.maxHeight = '';
            }
        });

        if (window.innerWidth <= 1100) return;
        if (!recommendationCard || !uploader || !creatorSection || !relatedSection) return;

        const mainHeight = Math.ceil(main.getBoundingClientRect().height);
        if (!mainHeight) return;

        side.style.height = mainHeight + 'px';
        side.style.maxHeight = mainHeight + 'px';
        side.style.overflow = 'hidden';

        const sideStyle = window.getComputedStyle(side);
        const sidePaddingTop = parseFloat(sideStyle.paddingTop || '0') || 0;
        const sidePaddingBottom = parseFloat(sideStyle.paddingBottom || '0') || 0;
        const sideGap = getGapValue(sideStyle);
        const uploaderHeight = outerHeight(uploader);

        const recommendationHeight = Math.max(0, mainHeight - sidePaddingTop - sidePaddingBottom - uploaderHeight - sideGap);
        recommendationCard.style.height = recommendationHeight + 'px';
        recommendationCard.style.maxHeight = recommendationHeight + 'px';
        recommendationCard.style.overflow = 'hidden';

        const cardStyle = window.getComputedStyle(recommendationCard);
        const cardPaddingTop = parseFloat(cardStyle.paddingTop || '0') || 0;
        const cardPaddingBottom = parseFloat(cardStyle.paddingBottom || '0') || 0;
        const sectionsGap = getGapValue(cardStyle);
        const splitAvailable = Math.max(0, recommendationHeight - cardPaddingTop - cardPaddingBottom - sectionsGap);
        const creatorHeight = Math.floor(splitAvailable / 2);
        const relatedHeight = splitAvailable - creatorHeight;

        fitRecommendationSection(creatorSection, creatorHeight);
        fitRecommendationSection(relatedSection, relatedHeight);
    }

    const player = document.getElementById('detailVideoPlayer');
    function setVideoFrameOrientation() {
        const frame = document.querySelector('.detail-video-frame--video');
        const main = document.querySelector('.detail-main');
        if (!frame || !main || !player || !player.videoWidth || !player.videoHeight) return;
        frame.classList.remove('is-portrait', 'is-landscape', 'is-square');
        const ratio = player.videoWidth / player.videoHeight;
        const kind = ratio < 0.85 ? 'portrait' : ratio > 1.15 ? 'landscape' : 'square';
        frame.classList.add('is-' + kind);
        main.dataset.mediaOrientation = kind;
    }

    function fitRecommendationSection(section, sectionHeight, safetySpace) {
        if (!section) return;
        const heading = section.querySelector('.recommendation-card__heading');
        const list = section.querySelector('.recommendation-list--compact');
        if (!list) return;

        const emptyCard = list.querySelector('.recommendation-empty');
        const items = Array.from(list.querySelectorAll('.recommendation-item--card'));

        list.style.height = '';
        list.style.maxHeight = '';
        list.style.overflowX = 'hidden';
        list.style.overflowY = 'auto';
        items.forEach((item) => { item.style.display = 'grid'; });
        if (emptyCard) {
            emptyCard.style.display = 'block';
            emptyCard.style.height = 'auto';
            emptyCard.style.maxHeight = 'none';
            emptyCard.style.minHeight = '0';
        }

        const sectionStyle = window.getComputedStyle(section);
        const headingStyle = heading ? window.getComputedStyle(heading) : null;
        const headingHeight = heading ? Math.ceil(heading.getBoundingClientRect().height) : 0;
        const headingMarginBottom = headingStyle ? (parseFloat(headingStyle.marginBottom || '0') || 0) : 0;
        const paddingTop = parseFloat(sectionStyle.paddingTop || '0') || 0;
        const paddingBottom = parseFloat(sectionStyle.paddingBottom || '0') || 0;

        let listHeight = Math.floor(sectionHeight - paddingTop - paddingBottom - headingHeight - headingMarginBottom - safetySpace);
        listHeight = Math.max(0, listHeight);
        list.style.height = listHeight + 'px';
        list.style.maxHeight = listHeight + 'px';

        if (!items.length && emptyCard) {
            emptyCard.style.maxHeight = Math.min(listHeight, 72) + 'px';
        }
    }

    function syncDetailColumns() {
        const main = document.querySelector('.detail-main');
        const side = document.querySelector('.detail-side');
        if (!main || !side) return;

        const recommendationCard = side.querySelector('.recommendation-card');
        const creatorSection = side.querySelector('.recommendation-card__section--creator');
        const relatedSection = side.querySelector('.recommendation-card__section--related');
        const uploader = side.querySelector('.uploader-card');

        side.style.height = '';
        side.style.maxHeight = '';
        side.style.overflow = '';
        if (recommendationCard) {
            recommendationCard.style.height = '';
            recommendationCard.style.maxHeight = '';
        }
        [creatorSection, relatedSection].forEach((section) => {
            if (!section) return;
            section.style.height = '';
            section.style.maxHeight = '';
            const list = section.querySelector('.recommendation-list--compact');
            if (list) {
                list.style.height = '';
                list.style.maxHeight = '';
            }
        });

        if (window.innerWidth <= 1100) return;
        if (!recommendationCard || !uploader || !creatorSection || !relatedSection) return;

        const mainHeight = Math.ceil(main.offsetHeight);
        if (!mainHeight) return;

        side.style.height = mainHeight + 'px';
        side.style.maxHeight = mainHeight + 'px';
        side.style.overflow = 'hidden';

        const sideStyle = window.getComputedStyle(side);
        const sidePaddingTop = parseFloat(sideStyle.paddingTop || '0') || 0;
        const sidePaddingBottom = parseFloat(sideStyle.paddingBottom || '0') || 0;
        const sideGap = 16;
        const uploaderHeight = Math.ceil(uploader.offsetHeight);
        const rightContentHeight = Math.max(0, mainHeight - sidePaddingTop - sidePaddingBottom - uploaderHeight - sideGap);

        recommendationCard.style.height = rightContentHeight + 'px';
        recommendationCard.style.maxHeight = rightContentHeight + 'px';
        recommendationCard.style.overflow = 'hidden';

        const cardStyle = window.getComputedStyle(recommendationCard);
        const cardPaddingTop = parseFloat(cardStyle.paddingTop || '0') || 0;
        const cardPaddingBottom = parseFloat(cardStyle.paddingBottom || '0') || 0;
        const sectionsGap = 14;
        const sectionsAvailable = Math.max(0, rightContentHeight - cardPaddingTop - cardPaddingBottom - sectionsGap);
        const sectionHeight = Math.floor(sectionsAvailable / 2);
        const safetySpace = 16;

        [creatorSection, relatedSection].forEach((section) => {
            section.style.height = sectionHeight + 'px';
            section.style.maxHeight = sectionHeight + 'px';
            section.style.overflow = 'hidden';
            fitRecommendationSection(section, sectionHeight, safetySpace);
        });
    }

    let syncTimer = null;
    function requestDetailSync() {
        window.clearTimeout(syncTimer);
        syncTimer = window.setTimeout(syncDetailColumns, 60);
    }

    if (player) {
        player.addEventListener('loadedmetadata', function () {
            setVideoFrameOrientation();
            requestDetailSync();
        });
    }

    // View counting is handled directly in the Django detail view so that
    // every actual page open is recorded reliably, including repeated visits.

    const mainImage = document.getElementById('detailGalleryImage');
    const thumbButtons = Array.from(document.querySelectorAll('.detail-gallery__thumb'));
    if (mainImage && thumbButtons.length) {
        const counter = document.getElementById('detailGalleryCounter');
        const prevButton = document.getElementById('detailGalleryPrev');
        const nextButton = document.getElementById('detailGalleryNext');
        const openButton = document.getElementById('detailGalleryOpen');
        const zoomButton = document.getElementById('detailGalleryZoom');
        const lightboxEl = document.getElementById('detailImageModal');
        const lightboxImage = document.getElementById('detailLightboxImage');
        const lightboxPrev = document.getElementById('detailLightboxPrev');
        const lightboxNext = document.getElementById('detailLightboxNext');
        const lightboxModal = lightboxEl ? new bootstrap.Modal(lightboxEl) : null;
        const items = thumbButtons.map((button, index) => ({
            index,
            url: button.dataset.url,
            label: button.dataset.label || (button.querySelector('img') ? button.querySelector('img').alt : '')
        }));
        let activeIndex = 0;
        const imageFrame = document.getElementById('detailImageFrame');

        function updateImageFrameClass() {
            if (!mainImage || !imageFrame || !mainImage.naturalWidth || !mainImage.naturalHeight) return;
            imageFrame.classList.remove('is-portrait', 'is-landscape', 'is-square');
            const ratio = mainImage.naturalWidth / mainImage.naturalHeight;
            if (ratio < 0.85) imageFrame.classList.add('is-portrait');
            else if (ratio > 1.15) imageFrame.classList.add('is-landscape');
            else imageFrame.classList.add('is-square');
            requestDetailSync();
        }

        function renderGallery(index) {
            if (!items[index]) return;
            activeIndex = index;
            const item = items[index];
            mainImage.src = item.url;
            mainImage.alt = item.label;
            thumbButtons.forEach((button, buttonIndex) => {
                button.classList.toggle('is-active', buttonIndex === index);
            });
            if (counter) counter.textContent = (index + 1) + ' / ' + items.length;
            if (lightboxImage && lightboxModal) {
                lightboxImage.src = item.url;
                lightboxImage.alt = item.label;
            }
            if (mainImage.complete) updateImageFrameClass();
        }

        function stepGallery(direction) {
            const nextIndex = (activeIndex + direction + items.length) % items.length;
            renderGallery(nextIndex);
        }

        thumbButtons.forEach((button, index) => {
            button.addEventListener('click', function () { renderGallery(index); });
        });
        if (prevButton) prevButton.addEventListener('click', function () { stepGallery(-1); });
        if (nextButton) nextButton.addEventListener('click', function () { stepGallery(1); });
        if (openButton && lightboxModal) openButton.addEventListener('click', function () { lightboxModal.show(); });
        if (zoomButton && lightboxModal) zoomButton.addEventListener('click', function () { lightboxModal.show(); });
        if (lightboxPrev) lightboxPrev.addEventListener('click', function () { stepGallery(-1); });
        if (lightboxNext) lightboxNext.addEventListener('click', function () { stepGallery(1); });
        mainImage.addEventListener('load', updateImageFrameClass);
        if (mainImage.complete) updateImageFrameClass();
    }

    window.addEventListener('resize', requestDetailSync);

    document.querySelectorAll('.recommendation-item__thumb img, .detail-gallery__thumb img').forEach((img) => {
        if (!img.complete) {
            img.addEventListener('load', requestDetailSync, { once: true });
            img.addEventListener('error', requestDetailSync, { once: true });
        }
    });

    if (window.ResizeObserver) {
        const detailMain = document.querySelector('.detail-main');
        if (detailMain) {
            const observer = new ResizeObserver(requestDetailSync);
            observer.observe(detailMain);
        }
    }

    window.addEventListener('load', requestDetailSync);
    document.addEventListener('DOMContentLoaded', requestDetailSync);
    requestDetailSync();
})();
