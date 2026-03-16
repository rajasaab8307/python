from flask import Flask, request, jsonify
from mega import Mega
from werkzeug.utils import secure_filename
import os
import threading
import uuid

MEGA_EMAIL = "jashan.mann.055@gmail.com "
MEGA_PASSWORD = "jashanmannNimratrama@22"

UPLOAD_DIR = "uploads"

os.makedirs(UPLOAD_DIR, exist_ok=True)

mega = Mega()
m = mega.login(MEGA_EMAIL, MEGA_PASSWORD)

app = Flask(__name__)


# ---------------------------
# Upload worker
# ---------------------------

def upload_to_mega(path):

    try:
        m.upload(path)
    except Exception as e:
        print("Upload error:", e)

    if os.path.exists(path):
        os.remove(path)


# ---------------------------
# UI
# ---------------------------

@app.route("/")
def home():
    return """

<!DOCTYPE html>
<html>
<head>

<title>Luminary Cloud</title>

<meta name="viewport" content="width=device-width,initial-scale=1">

<style>

body{
margin:0;
font-family:system-ui;
background:#0b0f14;
color:white;
}

header{
padding:16px 25px;
font-size:22px;
border-bottom:1px solid #222;
}

.container{
max-width:1000px;
margin:auto;
padding:20px;
}

.search{
width:100%;
padding:12px;
background:#111;
border:1px solid #222;
border-radius:10px;
color:white;
}

.drop{
border:2px dashed #444;
padding:40px;
text-align:center;
border-radius:12px;
margin-top:20px;
cursor:pointer;
}

.files{
display:grid;
grid-template-columns:repeat(auto-fill,minmax(180px,1fr));
gap:14px;
margin-top:20px;
}

.file{
background:#111;
padding:10px;
border-radius:10px;
border:1px solid #222;
}

button{
margin-top:6px;
padding:6px 10px;
border:none;
background:#2e8bff;
color:white;
border-radius:6px;
cursor:pointer;
}

#progress{
margin-top:10px;
color:#aaa;
}

</style>
</head>

<body>

<header>Luminary Cloud</header>

<div class="container">

<input class="search" id="search" placeholder="Search files...">

<div class="drop" id="drop">
Drop files here or click to upload
<input type="file" id="fileInput" multiple hidden>
</div>

<div id="progress"></div>

<div class="files" id="files"></div>

</div>

<script>

let drop=document.getElementById("drop")
let input=document.getElementById("fileInput")

drop.onclick=()=>input.click()

drop.ondragover=e=>e.preventDefault()

drop.ondrop=e=>{
e.preventDefault()
uploadFiles(e.dataTransfer.files)
}

input.onchange=()=>{
uploadFiles(input.files)
}

function uploadFiles(files){

for(let file of files){

let form=new FormData()
form.append("file",file)

let xhr=new XMLHttpRequest()
xhr.open("POST","/upload")

xhr.upload.onprogress=e=>{
if(e.lengthComputable){

let percent=(e.loaded/e.total*100).toFixed(0)

document.getElementById("progress").innerText =
"Uploading "+file.name+" "+percent+"%"

}
}

xhr.onload=()=>{
document.getElementById("progress").innerText="Upload finished"
loadFiles()
}

xhr.send(form)

}

}

function deleteFile(id){

fetch("/delete/"+id)
.then(loadFiles)

}

function loadFiles(){

fetch("/files")
.then(r=>r.json())
.then(data=>{

let html=""

data.forEach(f=>{

html+=`
<div class="file" data-name="${f.name}">
<b>${f.name}</b><br>
${(f.size/1024/1024).toFixed(2)} MB<br>
<a href="${f.link}" target="_blank">Share</a><br>
<button onclick="deleteFile('${f.id}')">Delete</button>
</div>
`

})

document.getElementById("files").innerHTML=html

})

}

document.getElementById("search").oninput=function(){

let term=this.value.toLowerCase()

document.querySelectorAll(".file").forEach(f=>{

f.style.display =
f.dataset.name.toLowerCase().includes(term)
? "block"
: "none"

})

}

loadFiles()

</script>

</body>
</html>
"""


# ---------------------------
# Upload
# ---------------------------

@app.route("/upload", methods=["POST"])
def upload():

    if "file" not in request.files:
        return jsonify({"error":"no file"}),400

    file = request.files["file"]

    filename = secure_filename(file.filename)

    unique_name = str(uuid.uuid4()) + "_" + filename

    path = os.path.join(UPLOAD_DIR, unique_name)

    file.save(path)

    threading.Thread(
        target=upload_to_mega,
        args=(path,),
        daemon=True
    ).start()

    return jsonify({"ok":True})


# ---------------------------
# List files
# ---------------------------

@app.route("/files")
def files():

    files = m.get_files()

    data=[]

    for f in files:

        if files[f]["t"] == 0:

            name = files[f]["a"]["n"]
            size = files[f]["s"]

            link = m.get_upload_link(f)

            data.append({
                "id":f,
                "name":name,
                "size":size,
                "link":link
            })

    return jsonify(data)


# ---------------------------
# Delete
# ---------------------------

@app.route("/delete/<id>")
def delete(id):

    try:
        m.destroy(id)
        return jsonify({"ok":True})
    except:
        return jsonify({"error":"delete failed"})


app.run(host="0.0.0.0",port=5000,threaded=True)  
