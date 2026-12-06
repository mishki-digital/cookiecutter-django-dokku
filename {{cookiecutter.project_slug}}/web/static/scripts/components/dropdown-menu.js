const DropdownDefaultOptions = {
    trigger: '[dropdown-trigger]',
    content: '[dropdown-content]',
    initial_state: 'closed',
};

class Dropdown {

    constructor(element, opts) {
        this.opts = DropdownDefaultOptions;
        if (opts) {
            this.opts = Object.assign(DropdownDefaultOptions, opts);
        }
        this.element = element;
        this.trigger = this.element.querySelector(this.opts.trigger);
        this.submenu = this.element.querySelector(this.opts.content);
        this.trigger.addEventListener('click', this.handleEvent.bind(this));
        this.state = this.opts.initial_state;

        // Pre-bind the click handler so the reference remains consistent
        this.documentClickHandler = this.click.bind(this);
    }

    handleEvent(e) {
        e.preventDefault();
        if (e.target === this.trigger) {
            this.toggleState();
        }
    }

    setState(state) {
        this.state = state;
        switch (state) {
            case 'closing':
                document.removeEventListener('click', this.documentClickHandler);
                this.submenu.classList.add('closing');
                this.submenu.classList.remove('opened');
                this.submenu.addEventListener('animationend', (e) => {
                    e.preventDefault();
                    e.stopPropagation();
                    this.setState('closed');
                }, {once: true});
                break;
            case 'opening':
                document.addEventListener('click', this.documentClickHandler);
                this.submenu.classList.remove('closed');
                this.submenu.classList.add('opening');
                this.element.classList.add("opened");
                this.submenu.addEventListener('animationend', (e) => {
                    e.preventDefault();
                    e.stopPropagation();
                    this.setState('opened');
                }, {once: true});
                break;
            case 'opened':
                this.submenu.classList.add('opened');
                this.submenu.classList.remove('opening');
                break;
            case 'closed':
                this.submenu.classList.add('closed');
                this.submenu.classList.remove('closing');
                this.element.classList.remove("opened");


        }
    }

    toggleState() {
        if (this.state === 'closed') {
            this.open();
        }

        if (this.state === 'opened')  {
            this.close();
        }
    }

    open() {
        if (this.state !== 'closed') return; // Prevent opening if already open
        this.setState('opening');
    }

    close() {
        if (this.state === 'closed') return; // Prevent closing if already closed
        if (this.state !== 'closed') {
            this.setState('closing');
        }
    }

    click(e) {
        // Ensure clicks outside the dropdown trigger the close action
        if (!this.element.contains(e.target)) {
            this.close();
        }
    }
}


export function initializeDropdownMenus() {

    const dropdownElements = document.querySelectorAll('[dropdown]');
    dropdownElements.forEach((dropdownMenuElement) => {
        const menu = new Dropdown(dropdownMenuElement);
    });

}