
const imageInput = document.getElementById("imageInput");
const previewImage = document.getElementById("previewImage");
const previewTitle = document.getElementById("previewTitle");
const analyzeBtn = document.getElementById("analyzeBtn");
const resultMessage = document.getElementById("resultMessage");
const analysisStatus = document.getElementById("analysisStatus");

let selectedImage = null;

// ALLOWED FILE FORMATS
const allowedExtensions = ["jpg", "jpeg", "png"];
const allowedMimeTypes = ["image/jpeg", "image/png"];

// IMAGE UPLOAD VALIDATION
imageInput.addEventListener("change", function () {
    const file = this.files[0];

    selectedImage = null;

    if (!file) return;

    const extension = file.name.split(".").pop().toLowerCase();

    if (
        !allowedExtensions.includes(extension) ||
        !allowedMimeTypes.includes(file.type)
    ) {
        alert("Invalid file! Please upload JPG, JPEG or PNG only.");

        this.value = "";
        previewImage.src = "";
        previewImage.style.display = "none";
        previewTitle.style.display = "none";

        resultMessage.innerHTML =
            '<p style="color:#ff6b6b;">Invalid file format. Please select a JPG, JPEG or PNG image.</p>';

        analysisStatus.textContent = "Invalid File";
        return;
    }

    selectedImage = file;

    const reader = new FileReader();

    reader.onload = function (event) {
        previewImage.src = event.target.result;
        previewImage.style.display = "inline-block";
        previewTitle.style.display = "block";
    };

    reader.readAsDataURL(file);

    resultMessage.innerHTML =
        '<p>Image uploaded successfully! Ready for analysis.</p>';

    analysisStatus.textContent = "Ready";
});

// ANALYZE BUTTON
analyzeBtn.addEventListener("click", async function () {

    if (!selectedImage) {
        alert("Please upload a valid microscope image first!");
        return;
    }

    const extension = selectedImage.name.split(".").pop().toLowerCase();

    if (
        !allowedExtensions.includes(extension) ||
        !allowedMimeTypes.includes(selectedImage.type)
    ) {
        alert("Only JPG, JPEG and PNG files are allowed.");
        return;
    }

    const formData = new FormData();
    formData.append("image", selectedImage);

    analyzeBtn.disabled = true;
    analyzeBtn.textContent = "Analyzing...";

    analysisStatus.textContent = "Processing";
    resultMessage.innerHTML = "<p>Analyzing image. Please wait...</p>";

    try {
        const response = await fetch("/analyze", {
            method: "POST",
            body: formData
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Analysis failed");
        }

        document.getElementById("imageCount").textContent =
            result.image_count;

        document.getElementById("particleCount").textContent =
            result.particle_count;

        analysisStatus.textContent = "Completed";

        resultMessage.innerHTML = `
            <h3>Analysis Completed ✓</h3>

            <p>Detected Regions: ${result.particle_count}</p>
            <p>Method: ${result.method}</p>
            <p>${result.message}</p>

            <h3 style="margin-top:20px;">
                Detected Particle Image
            </h3>

            <img
                src="${result.result_image}?t=${Date.now()}"
                alt="Processed image"
                style="width:100%;max-width:650px;border-radius:12px;margin-top:15px;"
            >

            <br><br>

            <a href="${result.result_image}" download
               style="color:#22d3ee;">
               Download Processed Image
            </a>

            <br><br>

            <a href="${result.report_url}" download
               style="color:#34d399;font-weight:bold;">
               Download PDF Analysis Report
            </a>
        `;

    } catch (error) {
        analysisStatus.textContent = "Failed";

        resultMessage.innerHTML = `
            <p style="color:#ff6b6b;">
                Error: ${error.message}
            </p>
        `;

        console.error("Analysis Error:", error);

    } finally {
        analyzeBtn.disabled = false;
        analyzeBtn.textContent = "Analyze Image →";
    }
});
