document.addEventListener('DOMContentLoaded', function () {
    const banner = document.getElementById('homeBanner');
    const topGrid = document.getElementById('homeTopGrid');
    const titleEl = document.getElementById('bannerCurrentTitle');
    const slides = Array.from(document.querySelectorAll('.bili-banner__slide'));
    const dots = Array.from(document.querySelectorAll('.bili-banner__dot'));
    const prevBtn = document.getElementById('bannerPrev');
    const nextBtn = document.getElementById('bannerNext');

    if (!banner || !slides.length) return;

    let current = 0;
    let timer = null;

    function syncBannerHeight() {
        if (!topGrid || window.innerWidth <= 1180) {
            banner.style.height = '';
            return;
        }
        const gridHeight = topGrid.offsetHeight;
        if (gridHeight > 0) {
            banner.style.height = gridHeight + 'px';
        }
    }

    function showSlide(index) {
        slides.forEach((slide, i) => {
            slide.classList.toggle('is-active', i === index);
        });

        dots.forEach((dot, i) => {
            dot.classList.toggle('is-active', i === index);
        });

        const activeSlide = slides[index];
        if (titleEl && activeSlide) {
            titleEl.textContent = activeSlide.dataset.title || '';
        }

        current = index;
    }

    function nextSlide() {
        showSlide((current + 1) % slides.length);
    }

    function prevSlide() {
        showSlide((current - 1 + slides.length) % slides.length);
    }

    function startAuto() {
        stopAuto();
        if (slides.length <= 1) return;
        timer = setInterval(nextSlide, 3500);
    }

    function stopAuto() {
        if (timer) {
            clearInterval(timer);
            timer = null;
        }
    }

    function bindAdvance(button, handler) {
        if (!button) return;
        button.addEventListener('click', function (event) {
            event.preventDefault();
            event.stopPropagation();
            handler();
            startAuto();
        });
    }

    bindAdvance(nextBtn, nextSlide);
    bindAdvance(prevBtn, prevSlide);

    dots.forEach((dot) => {
        dot.addEventListener('click', function (event) {
            event.preventDefault();
            event.stopPropagation();
            showSlide(Number(this.dataset.index));
            startAuto();
        });
    });

    banner.addEventListener('mouseenter', stopAuto);
    banner.addEventListener('mouseleave', startAuto);

    window.addEventListener('resize', syncBannerHeight);

    showSlide(0);
    syncBannerHeight();
    startAuto();
});
