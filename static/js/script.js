/**
 * Quickpack Inventory System - Client-Side JavaScript
 * Handles interactive features and form validations
 */

// ============================================================================
// DOCUMENT READY
// ============================================================================

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    initTooltips();

    // Auto-dismiss alerts after 5 seconds
    autoDismissAlerts();

    // Form validation
    setupFormValidation();

    // Confirm deletions
    setupDeleteConfirmations();

    // Date input defaults
    setupDateInputs();

    // Table search
    setupTableSearch();
});

// ============================================================================
// TOOLTIP INITIALIZATION
// ============================================================================

function initTooltips() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

// ============================================================================
// ALERT AUTO-DISMISS
// ============================================================================

function autoDismissAlerts() {
    const alerts = document.querySelectorAll('.alert:not(.alert-permanent)');
    alerts.forEach(function(alert) {
        // Errors and warnings stay until manually closed
        if (alert.classList.contains('alert-danger') || alert.classList.contains('alert-warning')) {
            return;
        }
        setTimeout(function() {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });
}

// ============================================================================
// FORM VALIDATION
// ============================================================================

function setupFormValidation() {
    // Fetch all forms that need validation
    const forms = document.querySelectorAll('.needs-validation');

    // Loop over them and prevent submission if invalid
    Array.from(forms).forEach(function(form) {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        }, false);
    });

    // Custom validation for quantity inputs
    const quantityInputs = document.querySelectorAll('input[name="quantity"]');
    quantityInputs.forEach(function(input) {
        input.addEventListener('input', function() {
            if (parseFloat(this.value) <= 0) {
                this.setCustomValidity('Quantity must be greater than zero');
            } else {
                this.setCustomValidity('');
            }
        });
    });
}

// ============================================================================
// DELETE CONFIRMATIONS
// ============================================================================

function setupDeleteConfirmations() {
    const deleteForms = document.querySelectorAll('form[action*="delete"]');

    deleteForms.forEach(function(form) {
        form.addEventListener('submit', function(event) {
            const confirmed = confirm('Are you sure you want to delete this item? This action cannot be undone.');
            if (!confirmed) {
                event.preventDefault();
            }
        });
    });
}

// ============================================================================
// DATE INPUT HELPERS
// ============================================================================

function setupDateInputs() {
    // Set today's date as default for date inputs without a value
    const dateInputs = document.querySelectorAll('input[type="date"]:not([value])');
    const today = new Date().toISOString().split('T')[0];

    dateInputs.forEach(function(input) {
        if (!input.value) {
            input.value = today;
        }
    });
}

// ============================================================================
// TABLE SORTING (Optional Enhancement)
// ============================================================================

function setupTableSorting() {
    const tables = document.querySelectorAll('table.sortable');

    tables.forEach(function(table) {
        const headers = table.querySelectorAll('th');

        headers.forEach(function(header, index) {
            header.style.cursor = 'pointer';
            header.addEventListener('click', function() {
                sortTable(table, index);
            });
        });
    });
}

function sortTable(table, column) {
    const tbody = table.tBodies[0];
    const rows = Array.from(tbody.querySelectorAll('tr'));

    // Determine sort direction
    const currentDirection = table.dataset.sortDirection || 'asc';
    const newDirection = currentDirection === 'asc' ? 'desc' : 'asc';

    // Sort rows
    rows.sort(function(a, b) {
        const aValue = a.cells[column].textContent.trim();
        const bValue = b.cells[column].textContent.trim();

        if (newDirection === 'asc') {
            return aValue.localeCompare(bValue, undefined, {numeric: true});
        } else {
            return bValue.localeCompare(aValue, undefined, {numeric: true});
        }
    });

    // Update table
    rows.forEach(function(row) {
        tbody.appendChild(row);
    });

    table.dataset.sortDirection = newDirection;
}

// ============================================================================
// PRINT FUNCTIONALITY
// ============================================================================

function printReport() {
    window.print();
}

// ============================================================================
// EXPORT TO CSV (Optional Enhancement)
// ============================================================================

function exportTableToCSV(tableId, filename) {
    const table = document.getElementById(tableId);
    if (!table) return;

    let csv = [];
    const rows = table.querySelectorAll('tr');

    rows.forEach(function(row) {
        const cols = row.querySelectorAll('td, th');
        const csvRow = [];

        cols.forEach(function(col) {
            csvRow.push('"' + col.textContent.trim().replace(/"/g, '""') + '"');
        });

        csv.push(csvRow.join(','));
    });

    downloadCSV(csv.join('\n'), filename);
}

function downloadCSV(csv, filename) {
    const csvFile = new Blob([csv], {type: 'text/csv'});
    const downloadLink = document.createElement('a');

    downloadLink.download = filename;
    downloadLink.href = window.URL.createObjectURL(csvFile);
    downloadLink.style.display = 'none';

    document.body.appendChild(downloadLink);
    downloadLink.click();
    document.body.removeChild(downloadLink);
}

// ============================================================================
// LOADING SPINNER
// ============================================================================

function showLoading() {
    const loadingDiv = document.createElement('div');
    loadingDiv.id = 'loading-spinner';
    loadingDiv.className = 'position-fixed top-50 start-50 translate-middle';
    loadingDiv.innerHTML = '<div class="spinner-border text-primary" role="status"><span class="visually-hidden">Loading...</span></div>';

    document.body.appendChild(loadingDiv);
}

function hideLoading() {
    const loadingDiv = document.getElementById('loading-spinner');
    if (loadingDiv) {
        loadingDiv.remove();
    }
}

// ============================================================================
// FORM AUTO-SAVE (Optional Enhancement)
// ============================================================================

function setupAutoSave() {
    const forms = document.querySelectorAll('[data-autosave="true"]');

    forms.forEach(function(form) {
        const inputs = form.querySelectorAll('input, textarea, select');

        inputs.forEach(function(input) {
            // Load saved value
            const savedValue = localStorage.getItem(input.name);
            if (savedValue && !input.value) {
                input.value = savedValue;
            }

            // Save on change
            input.addEventListener('change', function() {
                localStorage.setItem(input.name, input.value);
            });
        });

        // Clear on submit
        form.addEventListener('submit', function() {
            inputs.forEach(function(input) {
                localStorage.removeItem(input.name);
            });
        });
    });
}

// ============================================================================
// SEARCH FUNCTIONALITY
// ============================================================================

function setupTableSearch() {
    const searchInputs = document.querySelectorAll('[data-table-search]');

    searchInputs.forEach(function(input) {
        const tableId = input.dataset.tableSearch;
        const table = document.getElementById(tableId);

        if (!table) return;

        input.addEventListener('input', function() {
            const searchTerm = this.value.toLowerCase();
            const tbody = table.tBodies[0];
            const noResults = tbody.querySelector('[data-no-results]');
            const rows = tbody.querySelectorAll('tr:not([data-no-results])');

            let anyVisible = false;
            rows.forEach(function(row) {
                const matches = row.textContent.toLowerCase().includes(searchTerm);
                row.style.display = matches ? '' : 'none';
                if (matches) anyVisible = true;
            });

            if (noResults) {
                noResults.style.display = anyVisible ? 'none' : '';
            }
        });
    });
}

// ============================================================================
// UTILITY FUNCTIONS
// ============================================================================

// Format numbers with thousand separators
function formatNumber(num) {
    return num.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');
}

// Format date to local format
function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString();
}

// Show toast notification
function showToast(message, type = 'info') {
    const toastContainer = document.getElementById('toast-container') || createToastContainer();

    const toast = document.createElement('div');
    toast.className = `toast align-items-center text-white bg-${type} border-0`;
    toast.setAttribute('role', 'alert');
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">${message}</div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;

    toastContainer.appendChild(toast);

    const bsToast = new bootstrap.Toast(toast);
    bsToast.show();

    // Remove after hidden
    toast.addEventListener('hidden.bs.toast', function() {
        toast.remove();
    });
}

function createToastContainer() {
    const container = document.createElement('div');
    container.id = 'toast-container';
    container.className = 'position-fixed bottom-0 end-0 p-3';
    container.style.zIndex = '11';
    document.body.appendChild(container);
    return container;
}

// ============================================================================
// KEYBOARD SHORTCUTS
// ============================================================================

document.addEventListener('keydown', function(event) {
    // Ctrl/Cmd + S to save forms
    if ((event.ctrlKey || event.metaKey) && event.key === 's') {
        event.preventDefault();
        const form = document.querySelector('form');
        if (form) {
            form.submit();
        }
    }

    // Esc to close modals
    if (event.key === 'Escape') {
        const openModal = document.querySelector('.modal.show');
        if (openModal) {
            const modal = bootstrap.Modal.getInstance(openModal);
            modal.hide();
        }
    }
});

// ============================================================================
// CONSOLE LOG (DEVELOPMENT ONLY)
// ============================================================================

console.log('Quickpack Inventory System - JavaScript Loaded');
console.log('Version: 1.0.0');
