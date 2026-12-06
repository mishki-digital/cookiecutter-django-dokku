/**
 * Print Preview Toggle (F1)
 *
 * When the CMS toolbar is present, pressing F1 toggles the print stylesheet
 * on screen so editors can preview how the page will look when printed.
 *
 * A magenta dashed outline indicates that print preview mode is active.
 */
export function setupPrintPreview() {
    const toolbar = document.querySelector('.cms-toolbar');
    if (!toolbar) return;

    const link = document.getElementById('print-css');
    if (!link) return;

    document.addEventListener('keydown', function (e) {
        if (e.key === 'F1') {
            e.preventDefault();
            const active = link.media === 'all';
            link.media = active ? 'print' : 'all';
            document.body.style.outline = active ? '' : '3px dashed magenta';
            document.body.style.outlineOffset = active ? '' : '-3px';
        }
    });
}
