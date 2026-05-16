
function add_node_tooltips() {
    tippy('[data-tippy-content]', {
    tippy('[data-tippy-content]', {
        allowHTML: true,
        placement: 'bottom',
        theme: 'dark',  // 改为暗黑主题
        animation: 'fade',
        onShow(instance) {
            console.log('Tooltip shown for:', instance.reference.textContent);
        }
    });
    });
}

document.addEventListener("DOMContentLoaded", function (event) {
    add_node_tooltips();
});