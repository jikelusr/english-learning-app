// Shared utility functions for English Flow

document.addEventListener('DOMContentLoaded', () => {
    // Highlight current nav link
    const currentPath = window.location.pathname;
    document.querySelectorAll('.nav-links a').forEach(link => {
        const href = link.getAttribute('href');
        if (href === '/' && currentPath === '/') {
            link.style.borderBottomColor = '#111';
        } else if (href !== '/' && currentPath.startsWith(href)) {
            link.style.borderBottomColor = '#111';
        }
    });
});

// Debounce helper
function debounce(fn, delay) {
    let timer;
    return function(...args) {
        clearTimeout(timer);
        timer = setTimeout(() => fn.apply(this, args), delay);
    };
}
