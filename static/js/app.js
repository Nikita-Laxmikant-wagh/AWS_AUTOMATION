function showLoading(isVisible) {
    const overlay = document.getElementById('loadingOverlay');
    if (!overlay) return;
    overlay.classList.toggle('hidden', !isVisible);
    overlay.classList.toggle('flex', isVisible);
}

function showToast(message, type = 'success') {
    const toast = document.getElementById('toast');
    if (!toast) return;
    const colors = {
        success: 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300',
        error: 'border-rose-500/30 bg-rose-500/10 text-rose-300',
    };
    toast.className = `fixed right-4 bottom-4 z-50 rounded-xl border px-4 py-3 shadow-2xl ${colors[type] || colors.success}`;
    toast.textContent = message;
    toast.classList.remove('hidden');
    clearTimeout(showToast.timer);
    showToast.timer = setTimeout(() => toast.classList.add('hidden'), 3200);
}
