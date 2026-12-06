import {initializeDropdownMenus} from "./components/dropdown-menu";
import {setupPrintPreview} from "./components/print-preview";

export function init() {
    document.addEventListener('DOMContentLoaded', function () {
        initializeDropdownMenus();
        setupPrintPreview();
    });
}

