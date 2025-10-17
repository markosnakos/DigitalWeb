const api = "http://127.0.0.1:5000";

window.onload = () => {
    const searchButton = document.querySelector('#searchForm button');
    if (searchButton) {
        searchButton.onclick = searchButtonOnClick;
    }

    const productForm = document.getElementById('productForm');
    if (productForm) {
        productForm.onsubmit = productFormOnSubmit;
    }
}

const searchButtonOnClick = () => {
    const searchInput = document.getElementById('searchInput');
    if (searchInput && searchInput.value) {
        fetch(`${api}/search?name=${searchInput.value}`)
            .then(response => {
                if (!response.ok) {
                    throw new Error('Failed to fetch search results.');
                }
                return response.json();
            })
            .then(data => {
                displaySearchResults(Array.isArray(data) ? data : [data]);
            })
            .catch(error => {
                console.error('Error:', error);
                alert('Failed to fetch search results.');
            });
    }
}

const productFormOnSubmit = (event) => {
    event.preventDefault(); // Prevent the form from submitting in the traditional way

    // Collect data from form
    const productData = {
        name: document.getElementById('productName').value,
        production_year: document.getElementById('productProductionYear').value,
        price: document.getElementById('productPrice').value,
        color: document.getElementById('productColor').value,
        size: document.getElementById('productSize').value
    };

    // Send POST request to the API
    fetch(`${api}/add-product`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(productData)
    })
    .then(response => {
        if (!response.ok) {
            return response.json().then(err => { throw new Error(err.error); });
        }
        return response.json();
    })
    .then(data => {
        console.log('Product added:', data);
        alert('Product successfully added!');
        document.getElementById('productForm').reset(); // Optionally reset the form here
    })
    .catch(error => {
        console.error('Error adding product:', error);
        alert('Error adding product: ' + error.message);
    });
}

// Function to display search results
const displaySearchResults = (results) => {
    const resultsBody = document.getElementById('resultsBody');
    resultsBody.innerHTML = ''; // Clear previous results
    results.forEach(product => {
        const row = resultsBody.insertRow();
        row.insertCell(0).textContent = product._id; // Ensure correct field for ID
        row.insertCell(1).textContent = product.name;
        row.insertCell(2).textContent = product.production_year;
        row.insertCell(3).textContent = product.price;
        row.insertCell(4).textContent = product.color;
        row.insertCell(5).textContent = product.size;
    });
}