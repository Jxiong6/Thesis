// import React, { useState } from 'react';
// import './App.css';

// function App() {
//   const [uploadedFiles, setUploadedFiles] = useState([]);
//   const [searchQuery, setSearchQuery] = useState("");
//   const [analysisResults, setAnalysisResults] = useState({});
//   const [showCodeType, setShowCodeType] = useState(null);
//   const [showAnalysisResults, setShowAnalysisResults] = useState(true);
//   const [showFullCode, setShowFullCode] = useState(true);
//   const [expandedDetails, setExpandedDetails] = useState({});

//   const toggleDetail = (funcName, index) => {
//     const key = `${funcName}_${index}`;
//     setExpandedDetails(prev => ({
//       ...prev,
//       [key]: !prev[key]
//     }));
//   };

//   const handleFileChange = (e) => {
//     const file = e.target.files[0];
//     e.target.value = null;
//     if (!file) return;

//     if (!file.name.endsWith('.ipynb')) {
//       alert("❌ 请选择一个 .ipynb 文件");
//       return;
//     }

//     const isDuplicate = uploadedFiles.some(f => f.name === file.name);
//     if (isDuplicate) {
//       alert("⚠️ 此文件已上传过！");
//       return;
//     }

//     setUploadedFiles(prev => [...prev, file]);
//   };

//   const handleDelete = (filename) => {
//     setUploadedFiles(prev => prev.filter(f => f.name !== filename));
//     setAnalysisResults(prev => {
//       const newResults = { ...prev };
//       delete newResults[filename];
//       return newResults;
//     });
//     setShowCodeType(null);
//   };

//   const handleAnalyze = async (file) => {
//     const formData = new FormData();
//     formData.append("file", file);

//     try {
//       const res = await fetch("http://localhost:5000/analyze-upload", {
//         method: "POST",
//         body: formData
//       });

//       const result = await res.json();
//       if (result.error) {
//         alert("❌ 分析失败：" + result.error);
//         return;
//       }

//       setAnalysisResults(prev => ({
//         ...prev,
//         [file.name]: result
//       }));

//       setShowCodeType(null);
//     } catch (err) {
//       alert("❌ 请求失败：" + err.message);
//     }
//   };

//   const handleDownload = async (type, filename) => {
//     const data = analysisResults[filename];
//     const codeBlocks = type === "parallel" ? data.parallel_full_code : data.non_parallel_full_code;

//     if (!codeBlocks || codeBlocks.length === 0) {
//       alert("⚠️ 没有可下载的代码！");
//       return;
//     }

//     try {
//       const res = await fetch("http://localhost:5000/download-code", {
//         method: "POST",
//         headers: { "Content-Type": "application/json" },
//         body: JSON.stringify({
//           code_type: type,
//           code_blocks: codeBlocks,
//         }),
//       });

//       if (!res.ok) {
//         const errorData = await res.json();
//         throw new Error(errorData.error || "未知错误");
//       }

//       const blob = await res.blob();
//       const url = window.URL.createObjectURL(blob);
//       const a = document.createElement("a");
//       a.href = url;
//       a.download = `${filename.replace(/\.ipynb$/, '')}_${type}.ipynb`;
//       document.body.appendChild(a);
//       a.click();
//       a.remove();
//       window.URL.revokeObjectURL(url);
//     } catch (err) {
//       alert("❌ 下载失败：" + err.message);
//     }
//   };

//   const handleBuildContainer = async (filename, func) => {
//     if (!func.code) {
//       alert("❌ 找不到该函数的源代码");
//       return;
//     }
  
//     try {
//       const res = await fetch("http://localhost:5000/cythonize-container", {
//         method: "POST",
//         headers: { "Content-Type": "application/json" },
//         body: JSON.stringify({
//           code: func.code,
//           func_name: func.function
//         })
//       });
  
//       const result = await res.json();
//       if (result.status === "ok") {
//         alert("🚀 Docker 容器构建成功！\n" + result.message);
//       } else {
//         alert("❌ 构建失败：" + result.error);
//       }
//     } catch (err) {
//       alert("❌ 构建请求失败：" + err.message);
//     }
//   };
  
//   const filteredFiles = uploadedFiles.filter(f =>
//     f.name.toLowerCase().includes(searchQuery.toLowerCase())
//   );

//   return (
//     <div className="layout">
//       <div className="header">📊 识别可并行部分</div>

//       <div className="main">
//         <aside className="sidebar">
//           <h3>任务栏</h3>
//           <input type="file" accept=".ipynb" onChange={handleFileChange} />

//           <input
//             className="search-bar"
//             type="text"
//             placeholder="🔍 搜索上传的文件"
//             value={searchQuery}
//             onChange={(e) => setSearchQuery(e.target.value)}
//           />

//           <div className="file-preview">
//             <strong>📂 已上传:</strong>
//             <ul>
//               {filteredFiles.map((f, i) => (
//                 <li key={i} className="file-item">
//                   <span>{f.name}</span>
//                   <div className="file-buttons">
//                     <button onClick={() => handleAnalyze(f)}>检测并行性</button>
//                     <button onClick={() => handleDelete(f.name)}>删除</button>
//                   </div>
//                 </li>
//               ))}
//             </ul>
//           </div>

//           {Object.keys(analysisResults).length > 0 && (
//             <div className="file-preview">
//               <strong>🧾 已分析:</strong>
//               {Object.entries(analysisResults).map(([filename, data]) => (
//                 <div className="file-item" key={filename}>
//                   <span>{filename}</span>
//                   <div className="file-buttons">
//                     <button onClick={() => {
//                       setShowCodeType({ filename, type: "parallel" });
//                       setShowAnalysisResults(true);
//                       setShowFullCode(true);
//                     }}>显示 可并行完整代码</button>

//                     <button onClick={() => handleDownload("parallel", filename)}>下载 可并行代码</button>

//                     <button onClick={() => {
//                       setShowCodeType({ filename, type: "non_parallel" });
//                       setShowAnalysisResults(true);
//                       setShowFullCode(true);
//                     }}>显示 非并行完整代码</button>

//                     <button onClick={() => handleDownload("non_parallel", filename)}>下载 非并行代码</button>

//                     <button onClick={() => setShowCodeType(null)}>隐藏</button>
//                   </div>
//                 </div>
//               ))}
//             </div>
//           )}
//         </aside>

//         <main className="content">
//           <p>请上传并分析 Jupyter Notebook 文件。</p>

//           {showCodeType && (
//             <div className="result-block">

//               <div className="card">
//                 <div className="card-header">
//                   <h3>🧪 {showCodeType.filename} 的分析结果：</h3>
//                   <button onClick={() => setShowAnalysisResults(prev => !prev)}>
//                     {showAnalysisResults ? "隐藏分析结果" : "显示分析结果"}
//                   </button>
//                 </div>
//                 {showAnalysisResults && (
//                   <div className="card-body">
//                     {analysisResults[showCodeType.filename]?.results.map((func, idx) => {
//                       const key = `${func.function}_${idx}`;
//                       const isExpanded = expandedDetails[key];

//                       return (
//                         <div key={idx} className="result-item">
//                           <strong style={{ color: func.parallelizable ? 'green' : func.error ? 'orange' : 'red' }}>
//                             {func.parallelizable
//                               ? "✅ 可以并行 "
//                               : func.error
//                                 ? "⚠️ 错误: 分析错误 "
//                                 : "❌ 不可并行 "}
//                             函数：{func.function}（Cell {func.cell_index}）
//                           </strong>

//                           {func.parallelizable && (
//                             <div className="detail-block">
//                               <button
//                                 className="toggle-button"
//                                 onClick={() => toggleDetail(func.function, idx)}
//                               >
//                                 {isExpanded ? "🔽 隐藏分析详情" : "▶️ 显示分析详情"}
//                               </button>

//                               <button
//                                 className="toggle-button"
//                                 style={{ backgroundColor: "#f57c00", marginLeft: "8px" }}
//                                 onClick={() => handleBuildContainer(showCodeType.filename, func)}
//                               >
//                                 🚢 构建 Docker 容器
//                               </button>

//                               {isExpanded && (
//                                 <div className="detail-content">
//                                   {func.details.map((d, i) => (
//                                     <pre key={i}>
//                                       ➤ [代码 {d.index}] 评分: {d.score}
//                                       {"\n"}
//                                       {d.code}
//                                     </pre>
//                                   ))}
//                                 </div>
//                               )}
//                             </div>
//                           )}

//                           {func.error && (
//                             <div className="detail-block">
//                               <button
//                                 className="toggle-button"
//                                 onClick={() => toggleDetail(func.function, idx)}
//                               >
//                                 {isExpanded ? "🔽 隐藏错误详情" : "▶️ 展开错误详情"}
//                               </button>
//                               {isExpanded && (
//                                 <div className="detail-content">
//                                   <p style={{ color: "red", whiteSpace: "pre-wrap" }}>
//                                     {func.error}
//                                   </p>
//                                 </div>
//                               )}
//                             </div>
//                           )}
//                         </div>
//                       );
//                     })}
//                   </div>
//                 )}
//               </div>

//               <div className="card">
//                 <div className="card-header">
//                   <h3>{showCodeType.type === "parallel" ? "📘 可并行完整代码：" : "📕 非并行完整代码："}</h3>
//                   <button onClick={() => setShowFullCode(prev => !prev)}>
//                     {showFullCode ? "隐藏完整代码" : "显示完整代码"}
//                   </button>
//                 </div>
//                 {showFullCode && (
//                   <div className="card-body">
//                     <pre>
//                       {(showCodeType.type === "parallel"
//                         ? analysisResults[showCodeType.filename]?.parallel_full_code
//                         : analysisResults[showCodeType.filename]?.non_parallel_full_code
//                       )?.join("\n")}
//                     </pre>
//                   </div>
//                 )}
//               </div>

//             </div>
//           )}
//         </main>
//       </div>
//     </div>
//   );
// }

// export default App;





// import React, { useState } from 'react';
// import './App.css';

// function App() {
//   const [uploadedFiles, setUploadedFiles] = useState([]);
//   const [searchQuery, setSearchQuery] = useState("");
//   const [analysisResults, setAnalysisResults] = useState({});
//   const [showCodeType, setShowCodeType] = useState(null);
//   const [showAnalysisResults, setShowAnalysisResults] = useState(true);
//   const [showFullCode, setShowFullCode] = useState(true);
//   const [expandedDetails, setExpandedDetails] = useState({});

//   const toggleDetail = (funcName, index) => {
//     const key = `${funcName}_${index}`;
//     setExpandedDetails(prev => ({
//       ...prev,
//       [key]: !prev[key]
//     }));
//   };

//   const handleFileChange = (e) => {
//     const file = e.target.files[0];
//     e.target.value = null;
//     if (!file) return;

//     if (!file.name.endsWith('.ipynb')) {
//       alert("❌ Please select a .ipynb file");
//       return;
//     }

//     const isDuplicate = uploadedFiles.some(f => f.name === file.name);
//     if (isDuplicate) {
//       alert("⚠️ This file has already been uploaded!");
//       return;
//     }

//     setUploadedFiles(prev => [...prev, file]);
//   };

//   const handleDelete = (filename) => {
//     setUploadedFiles(prev => prev.filter(f => f.name !== filename));
//     setAnalysisResults(prev => {
//       const newResults = { ...prev };
//       delete newResults[filename];
//       return newResults;
//     });
//     setShowCodeType(null);
//   };

//   const handleAnalyze = async (file) => {
//     const formData = new FormData();
//     formData.append("file", file);

//     try {
//       const res = await fetch("http://localhost:5000/analyze-upload", {
//         method: "POST",
//         body: formData
//       });

//       const result = await res.json();
//       if (result.error) {
//         alert("❌ Analysis failed: " + result.error);
//         return;
//       }

//       setAnalysisResults(prev => ({
//         ...prev,
//         [file.name]: result
//       }));

//       setShowCodeType(null);
//     } catch (err) {
//       alert("❌ Request failed: " + err.message);
//     }
//   };

//   const handleDownload = async (type, filename) => {
//     const data = analysisResults[filename];
//     const codeBlocks = type === "parallel" ? data.parallel_full_code : data.non_parallel_full_code;

//     if (!codeBlocks || codeBlocks.length === 0) {
//       alert("⚠️ No code available for download!");
//       return;
//     }

//     try {
//       const res = await fetch("http://localhost:5000/download-code", {
//         method: "POST",
//         headers: { "Content-Type": "application/json" },
//         body: JSON.stringify({
//           code_type: type,
//           code_blocks: codeBlocks,
//         }),
//       });

//       if (!res.ok) {
//         const errorData = await res.json();
//         throw new Error(errorData.error || "Unknown error");
//       }

//       const blob = await res.blob();
//       const url = window.URL.createObjectURL(blob);
//       const a = document.createElement("a");
//       a.href = url;
//       a.download = `${filename.replace(/\.ipynb$/, '')}_${type}.ipynb`;
//       document.body.appendChild(a);
//       a.click();
//       a.remove();
//       window.URL.revokeObjectURL(url);
//     } catch (err) {
//       alert("❌ Download failed: " + err.message);
//     }
//   };

//   const handleBuildContainer = async (filename, func) => {
//     if (!func.code) {
//       alert("❌ Source code for this function was not found");
//       return;
//     }
  
//     try {
//       const res = await fetch("http://localhost:5000/cythonize-container", {
//         method: "POST",
//         headers: { "Content-Type": "application/json" },
//         body: JSON.stringify({
//           code: func.code,
//           func_name: func.function
//         })
//       });
  
//       const result = await res.json();
//       if (result.status === "ok") {
//         alert("🚀 Docker container build succeeded!\n" + result.message);
//       } else {
//         alert("❌ Build failed: " + result.error);
//       }
//     } catch (err) {
//       alert("❌ Build request failed: " + err.message);
//     }
//   };
  
//   const filteredFiles = uploadedFiles.filter(f =>
//     f.name.toLowerCase().includes(searchQuery.toLowerCase())
//   );

//   return (
//     <div className="layout">
//       <div className="header">📊 Parallelizable Code Detection</div>

//       <div className="main">
//         <aside className="sidebar">
//           <h3>Task Panel</h3>
//           <input type="file" accept=".ipynb" onChange={handleFileChange} />

//           <input
//             className="search-bar"
//             type="text"
//             placeholder="🔍 Search uploaded files"
//             value={searchQuery}
//             onChange={(e) => setSearchQuery(e.target.value)}
//           />

//           <div className="file-preview">
//             <strong>📂 Uploaded Files:</strong>
//             <ul>
//               {filteredFiles.map((f, i) => (
//                 <li key={i} className="file-item">
//                   <span>{f.name}</span>
//                   <div className="file-buttons">
//                     <button onClick={() => handleAnalyze(f)}>Analyze Parallelism</button>
//                     <button onClick={() => handleDelete(f.name)}>Delete</button>
//                   </div>
//                 </li>
//               ))}
//             </ul>
//           </div>

//           {Object.keys(analysisResults).length > 0 && (
//             <div className="file-preview">
//               <strong>🧾 Analyzed Files:</strong>
//               {Object.entries(analysisResults).map(([filename, data]) => (
//                 <div className="file-item" key={filename}>
//                   <span>{filename}</span>
//                   <div className="file-buttons">
//                     <button onClick={() => {
//                       setShowCodeType({ filename, type: "parallel" });
//                       setShowAnalysisResults(true);
//                       setShowFullCode(true);
//                     }}>Show Full Parallel Code</button>

//                     <button onClick={() => handleDownload("parallel", filename)}>Download Parallel Code</button>

//                     <button onClick={() => {
//                       setShowCodeType({ filename, type: "non_parallel" });
//                       setShowAnalysisResults(true);
//                       setShowFullCode(true);
//                     }}>Show Full Non-Parallel Code</button>

//                     <button onClick={() => handleDownload("non_parallel", filename)}>Download Non-Parallel Code</button>

//                     <button onClick={() => setShowCodeType(null)}>Hide</button>
//                   </div>
//                 </div>
//               ))}
//             </div>
//           )}
//         </aside>

//         <main className="content">
//           <p>Please upload and analyze your Jupyter Notebook files.</p>

//           {showCodeType && (
//             <div className="result-block">

//               <div className="card">
//                 <div className="card-header">
//                   <h3>🧪 Analysis Results for {showCodeType.filename}:</h3>
//                   <button onClick={() => setShowAnalysisResults(prev => !prev)}>
//                     {showAnalysisResults ? "Hide Analysis Results" : "Show Analysis Results"}
//                   </button>
//                 </div>
//                 {showAnalysisResults && (
//                   <div className="card-body">
//                     {analysisResults[showCodeType.filename]?.results.map((func, idx) => {
//                       const key = `${func.function}_${idx}`;
//                       const isExpanded = expandedDetails[key];

//                       return (
//                         <div key={idx} className="result-item">
//                           <strong style={{ color: func.parallelizable ? 'green' : func.error ? 'orange' : 'red' }}>
//                             {func.parallelizable
//                               ? "✅ Parallelizable "
//                               : func.error
//                                 ? "⚠️ Error: Analysis Failed "
//                                 : "❌ Not Parallelizable "}
//                             Function: {func.function} (Cell {func.cell_index})
//                           </strong>

//                           {func.parallelizable && (
//                             <div className="detail-block">
//                               <button
//                                 className="toggle-button"
//                                 onClick={() => toggleDetail(func.function, idx)}
//                               >
//                                 {isExpanded ? "🔽 Hide Details" : "▶️ Show Details"}
//                               </button>

//                               <button
//                                 className="toggle-button"
//                                 style={{ backgroundColor: "#f57c00", marginLeft: "8px" }}
//                                 onClick={() => handleBuildContainer(showCodeType.filename, func)}
//                               >
//                                 🚢 Build Docker Container
//                               </button>

//                               {isExpanded && (
//                                 <div className="detail-content">
//                                   {func.details.map((d, i) => (
//                                     <pre key={i}>
//                                       ➤ [Code {d.index}] Score: {d.score}
//                                       {"\n"}
//                                       {d.code}
//                                     </pre>
//                                   ))}
//                                 </div>
//                               )}
//                             </div>
//                           )}

//                           {func.error && (
//                             <div className="detail-block">
//                               <button
//                                 className="toggle-button"
//                                 onClick={() => toggleDetail(func.function, idx)}
//                               >
//                                 {isExpanded ? "🔽 Hide Error Details" : "▶️ Show Error Details"}
//                               </button>
//                               {isExpanded && (
//                                 <div className="detail-content">
//                                   <p style={{ color: "red", whiteSpace: "pre-wrap" }}>
//                                     {func.error}
//                                   </p>
//                                 </div>
//                               )}
//                             </div>
//                           )}
//                         </div>
//                       );
//                     })}
//                   </div>
//                 )}
//               </div>

//               <div className="card">
//                 <div className="card-header">
//                   <h3>{showCodeType.type === "parallel" ? "📘 Full Parallel Code:" : "📕 Full Non-Parallel Code:"}</h3>
//                   <button onClick={() => setShowFullCode(prev => !prev)}>
//                     {showFullCode ? "Hide Full Code" : "Show Full Code"}
//                   </button>
//                 </div>
//                 {showFullCode && (
//                   <div className="card-body">
//                     <pre>
//                       {(showCodeType.type === "parallel"
//                         ? analysisResults[showCodeType.filename]?.parallel_full_code
//                         : analysisResults[showCodeType.filename]?.non_parallel_full_code
//                       )?.join("\n")}
//                     </pre>
//                   </div>
//                 )}
//               </div>

//             </div>
//           )}
//         </main>
//       </div>
//     </div>
//   );
// }

// export default App;



// import React, { useState, useRef } from 'react';
// import './App.css';

// function App() {
//   const [uploadedFiles, setUploadedFiles] = useState([]);
//   const [searchQuery, setSearchQuery] = useState("");
//   const [analysisResults, setAnalysisResults] = useState({});
//   const [showCodeType, setShowCodeType] = useState(null);
//   const [showAnalysisResults, setShowAnalysisResults] = useState(true);
//   const [showFullCode, setShowFullCode] = useState(true);
//   const [expandedDetails, setExpandedDetails] = useState({});

//   // 右侧悬浮菜单相关
//   const [expandedMenu, setExpandedMenu] = useState(null);
//   const [menuPosition, setMenuPosition] = useState({ top: 0, right: 0 });
//   const menuButtonRefs = useRef({});

//   const toggleDetail = (funcName, index) => {
//     const key = `${funcName}_${index}`;
//     setExpandedDetails(prev => ({
//       ...prev,
//       [key]: !prev[key]
//     }));
//   };

//   const handleFileChange = (e) => {
//     const file = e.target.files[0];
//     e.target.value = null;
//     if (!file) return;

//     if (!file.name.endsWith('.ipynb')) {
//       alert("❌ Please select a .ipynb file");
//       return;
//     }

//     const isDuplicate = uploadedFiles.some(f => f.name === file.name);
//     if (isDuplicate) {
//       alert("⚠️ This file has already been uploaded!");
//       return;
//     }

//     setUploadedFiles(prev => [...prev, file]);
//   };

//   const handleDelete = (filename) => {
//     setUploadedFiles(prev => prev.filter(f => f.name !== filename));
//     setAnalysisResults(prev => {
//       const newResults = { ...prev };
//       delete newResults[filename];
//       return newResults;
//     });
//     setShowCodeType(null);
//     setExpandedMenu(null);
//   };

//   const handleAnalyze = async (file) => {
//     const formData = new FormData();
//     formData.append("file", file);

//     try {
//       const res = await fetch("http://localhost:5000/analyze-upload", {
//         method: "POST",
//         body: formData
//       });

//       const result = await res.json();
//       if (result.error) {
//         alert("❌ Analysis failed: " + result.error);
//         return;
//       }

//       setAnalysisResults(prev => ({
//         ...prev,
//         [file.name]: result
//       }));

//       setShowCodeType(null);
//       setExpandedMenu(null);
//     } catch (err) {
//       alert("❌ Request failed: " + err.message);
//     }
//   };

//   const handleDownload = async (type, filename) => {
//     const data = analysisResults[filename];
//     const codeBlocks = type === "parallel" ? data.parallel_full_code : data.non_parallel_full_code;

//     if (!codeBlocks || codeBlocks.length === 0) {
//       alert("⚠️ No code available for download!");
//       return;
//     }

//     try {
//       const res = await fetch("http://localhost:5000/download-code", {
//         method: "POST",
//         headers: { "Content-Type": "application/json" },
//         body: JSON.stringify({
//           code_type: type,
//           code_blocks: codeBlocks,
//         }),
//       });

//       if (!res.ok) {
//         const errorData = await res.json();
//         throw new Error(errorData.error || "Unknown error");
//       }

//       const blob = await res.blob();
//       const url = window.URL.createObjectURL(blob);
//       const a = document.createElement("a");
//       a.href = url;
//       a.download = `${filename.replace(/\.ipynb$/, '')}_${type}.ipynb`;
//       document.body.appendChild(a);
//       a.click();
//       a.remove();
//       window.URL.revokeObjectURL(url);
//       setExpandedMenu(null);
//     } catch (err) {
//       alert("❌ Download failed: " + err.message);
//     }
//   };

//   const handleBuildContainer = async (filename, func) => {
//     if (!func.code) {
//       alert("❌ Source code for this function was not found");
//       return;
//     }
  
//     try {
//       const res = await fetch("http://localhost:5000/cythonize-container", {
//         method: "POST",
//         headers: { "Content-Type": "application/json" },
//         body: JSON.stringify({
//           code: func.code,
//           func_name: func.function
//         })
//       });
  
//       const result = await res.json();
//       if (result.status === "ok") {
//         alert("🚀 Docker container build succeeded!\n" + result.message);
//       } else {
//         alert("❌ Build failed: " + result.error);
//       }
//     } catch (err) {
//       alert("❌ Build request failed: " + err.message);
//     }
//   };

//   // 计算菜单位置，右侧悬浮
//   const handleMenuToggle = (filename) => {
//     if (expandedMenu === filename) {
//       setExpandedMenu(null);
//     } else {
//       const btn = menuButtonRefs.current[filename];
//       if (btn) {
//         const rect = btn.getBoundingClientRect();
//         setMenuPosition({
//           top: rect.bottom + window.scrollY,
//           right: window.innerWidth - rect.right - window.scrollX,
//         });
//       }
//       setExpandedMenu(filename);
//     }
//   };

//   const filteredFiles = uploadedFiles.filter(f =>
//     f.name.toLowerCase().includes(searchQuery.toLowerCase())
//   );

//   return (
//     <div className="layout">
//       <div className="header">📊 Parallelizable Code Detection</div>

//       <div className="main">
//         <aside className="sidebar">
//           <h3>Task Panel</h3>
//           <input type="file" accept=".ipynb" onChange={handleFileChange} />

//           <input
//             className="search-bar"
//             type="text"
//             placeholder="🔍 Search uploaded files"
//             value={searchQuery}
//             onChange={(e) => setSearchQuery(e.target.value)}
//           />

//           <div className="file-preview">
//             <strong>📂 Uploaded Files:</strong>
//             <ul>
//               {filteredFiles.map((f, i) => (
//                 <li key={i} className="file-item">
//                   <span className="file-name">{f.name}</span>
//                   <div className="file-buttons">
//                     <button onClick={() => handleAnalyze(f)}>Analyze Parallelism</button>
//                     <button onClick={() => handleDelete(f.name)}>Delete</button>
//                   </div>
//                 </li>
//               ))}
//             </ul>
//           </div>

//           {Object.keys(analysisResults).length > 0 && (
//             <div className="file-preview">
//               <strong>🧾 Analyzed Files:</strong>
//               {Object.entries(analysisResults).map(([filename, data]) => (
//                 <div key={filename} className="file-item">
//                   <span className="file-name">{filename}</span>
//                   <div className="file-buttons">
//                     <button
//                       ref={el => (menuButtonRefs.current[filename] = el)}
//                       className="more-btn"
//                       onClick={() => handleMenuToggle(filename)}
//                       aria-label="More actions"
//                     >
//                       ⋮
//                     </button>

//                     {expandedMenu === filename && (
//                       <div
//                         className="dropdown-menu"
//                         style={{ top: menuPosition.top, right: menuPosition.right }}
//                       >
//                         <button
//                           onClick={() => {
//                             setShowCodeType({ filename, type: "parallel" });
//                             setShowAnalysisResults(true);
//                             setShowFullCode(true);
//                             setExpandedMenu(null);
//                           }}
//                         >
//                           Show Full Parallel Code
//                         </button>
//                         <button
//                           onClick={() => {
//                             handleDownload("parallel", filename);
//                             setExpandedMenu(null);
//                           }}
//                         >
//                           Download Parallel Code
//                         </button>
//                         <button
//                           onClick={() => {
//                             setShowCodeType({ filename, type: "non_parallel" });
//                             setShowAnalysisResults(true);
//                             setShowFullCode(true);
//                             setExpandedMenu(null);
//                           }}
//                         >
//                           Show Full Non-Parallel Code
//                         </button>
//                         <button
//                           onClick={() => {
//                             handleDownload("non_parallel", filename);
//                             setExpandedMenu(null);
//                           }}
//                         >
//                           Download Non-Parallel Code
//                         </button>
//                         <button onClick={() => setExpandedMenu(null)}>Hide</button>
//                       </div>
//                     )}
//                   </div>
//                 </div>
//               ))}
//             </div>
//           )}
//         </aside>

//         <main className="content">
//           <p>Please upload and analyze your Jupyter Notebook files.</p>

//           {showCodeType && (
//             <div className="result-block">

//               <div className="card">
//                 <div className="card-header">
//                   <h3>🧪 Analysis Results for {showCodeType.filename}:</h3>
//                   <button onClick={() => setShowAnalysisResults(prev => !prev)}>
//                     {showAnalysisResults ? "Hide Analysis Results" : "Show Analysis Results"}
//                   </button>
//                 </div>
//                 {showAnalysisResults && (
//                   <div className="card-body">
//                     {analysisResults[showCodeType.filename]?.results.map((func, idx) => {
//                       const key = `${func.function}_${idx}`;
//                       const isExpanded = expandedDetails[key];

//                       return (
//                         <div key={idx} className="result-item">
//                           <strong style={{ color: func.parallelizable ? 'green' : func.error ? 'orange' : 'red' }}>
//                             {func.parallelizable
//                               ? "✅ Parallelizable "
//                               : func.error
//                                 ? "⚠️ Error: Analysis Failed "
//                                 : "❌ Not Parallelizable "}
//                             Function: {func.function} (Cell {func.cell_index})
//                           </strong>

//                           {func.parallelizable && (
//                             <div className="detail-block">
//                               <button
//                                 className="toggle-button"
//                                 onClick={() => toggleDetail(func.function, idx)}
//                               >
//                                 {isExpanded ? "🔽 Hide Details" : "▶️ Show Details"}
//                               </button>

//                               <button
//                                 className="toggle-button"
//                                 style={{ backgroundColor: "#f57c00", marginLeft: "8px" }}
//                                 onClick={() => handleBuildContainer(showCodeType.filename, func)}
//                               >
//                                 🚢 Build Docker Container
//                               </button>

//                               {isExpanded && (
//                                 <div className="detail-content">
//                                   {func.details.map((d, i) => (
//                                     <pre key={i}>
//                                       ➤ [Code {d.index}] Score: {d.score}
//                                       {"\n"}
//                                       {d.code}
//                                     </pre>
//                                   ))}
//                                 </div>
//                               )}
//                             </div>
//                           )}

//                           {func.error && (
//                             <div className="detail-block">
//                               <button
//                                 className="toggle-button"
//                                 onClick={() => toggleDetail(func.function, idx)}
//                               >
//                                 {isExpanded ? "🔽 Hide Error Details" : "▶️ Show Error Details"}
//                               </button>
//                               {isExpanded && (
//                                 <div className="detail-content">
//                                   <p style={{ color: "red", whiteSpace: "pre-wrap" }}>
//                                     {func.error}
//                                   </p>
//                                 </div>
//                               )}
//                             </div>
//                           )}
//                         </div>
//                       );
//                     })}
//                   </div>
//                 )}
//               </div>

//               <div className="card">
//                 <div className="card-header">
//                   <h3>{showCodeType.type === "parallel" ? "📘 Full Parallel Code:" : "📕 Full Non-Parallel Code:"}</h3>
//                   <button onClick={() => setShowFullCode(prev => !prev)}>
//                     {showFullCode ? "Hide Full Code" : "Show Full Code"}
//                   </button>
//                 </div>
//                 {showFullCode && (
//                   <div className="card-body">
//                     <pre>
//                       {(showCodeType.type === "parallel"
//                         ? analysisResults[showCodeType.filename]?.parallel_full_code
//                         : analysisResults[showCodeType.filename]?.non_parallel_full_code
//                       )?.join("\n")}
//                     </pre>
//                   </div>
//                 )}
//               </div>

//             </div>
//           )}
//         </main>
//       </div>
//     </div>
//   );
// }

// export default App;



// 除了下载setup button
// import React, { useState, useRef } from 'react';
// import './App.css';

// function App() {
//   const [uploadedFiles, setUploadedFiles] = useState([]);
//   const [fileNameDisplay, setFileNameDisplay] = useState('No file chosen');
//   const [searchQuery, setSearchQuery] = useState("");
//   const [analysisResults, setAnalysisResults] = useState({});
//   const [showCodeType, setShowCodeType] = useState(null);
//   const [showAnalysisResults, setShowAnalysisResults] = useState(true);
//   const [showFullCode, setShowFullCode] = useState(true);
//   const [expandedDetails, setExpandedDetails] = useState({});
//   const [expandedMenu, setExpandedMenu] = useState(null);
//   const [menuPosition, setMenuPosition] = useState({ top: 0, right: 0 });
//   const menuButtonRefs = useRef({});

//   const toggleDetail = (funcName, index) => {
//     const key = `${funcName}_${index}`;
//     setExpandedDetails(prev => ({
//       ...prev,
//       [key]: !prev[key]
//     }));
//   };

//   const handleFileChange = e => {
//     const file = e.target.files[0];
//     e.target.value = null;
//     if (!file) {
//       setFileNameDisplay('No file chosen');
//       return;
//     }
//     if (!file.name.endsWith('.ipynb')) {
//       alert('❌ Please select a .ipynb file');
//       setFileNameDisplay('No file chosen');
//       return;
//     }
//     if (uploadedFiles.some(f => f.name === file.name)) {
//       alert('⚠️ This file has already been uploaded!');
//       setFileNameDisplay('No file chosen');
//       return;
//     }
//     setUploadedFiles(prev => [...prev, file]);
//     setFileNameDisplay(file.name);
//   };

//   const handleDelete = filename => {
//     setUploadedFiles(prev => prev.filter(f => f.name !== filename));
//     setAnalysisResults(prev => {
//       const copy = { ...prev };
//       delete copy[filename];
//       return copy;
//     });
//     setShowCodeType(null);
//     setExpandedMenu(null);
//     setFileNameDisplay('No file chosen');
//   };

//   const handleAnalyze = async file => {
//     const formData = new FormData();
//     formData.append("file", file);
//     try {
//       const res = await fetch("http://localhost:5000/analyze-upload", {
//         method: "POST",
//         body: formData
//       });
//       const result = await res.json();
//       if (result.error) {
//         alert("❌ Analysis failed: " + result.error);
//       } else {
//         setAnalysisResults(prev => ({ ...prev, [file.name]: result }));
//       }
//     } catch (err) {
//       alert("❌ Request failed: " + err.message);
//     }
//   };

//   const handleDownload = async (type, filename) => {
//     const data = analysisResults[filename];
//     const codeBlocks = type === "parallel" ? data.parallel_full_code : data.non_parallel_full_code;
//     if (!codeBlocks || codeBlocks.length === 0) {
//       alert("⚠️ No code available for download!");
//       return;
//     }
//     try {
//       const res = await fetch("http://localhost:5000/download-code", {
//         method: "POST",
//         headers: { "Content-Type": "application/json" },
//         body: JSON.stringify({ code_type: type, code_blocks: codeBlocks })
//       });
//       if (!res.ok) {
//         const err = await res.json();
//         throw new Error(err.error || "Unknown error");
//       }
//       const blob = await res.blob();
//       const url = URL.createObjectURL(blob);
//       const a = document.createElement("a");
//       a.href = url;
//       a.download = `${filename.replace(/\.ipynb$/, '')}_${type}.ipynb`;
//       document.body.appendChild(a);
//       a.click();
//       a.remove();
//       URL.revokeObjectURL(url);
//     } catch (err) {
//       alert("❌ Download failed: " + err.message);
//     }
//   };

//   const handleBuildContainer = async (filename, func) => {
//     if (!func.code) {
//       alert("❌ Source code for this function was not found");
//       return;
//     }
//     try {
//       const res = await fetch("http://localhost:5000/cythonize-container", {
//         method: "POST",
//         headers: { "Content-Type": "application/json" },
//         body: JSON.stringify({ code: func.code, func_name: func.function })
//       });
//       const result = await res.json();
//       if (result.status === "ok") {
//         alert("🚀 Docker container build succeeded!\n" + result.message);
//       } else {
//         alert("❌ Build failed: " + result.error);
//       }
//     } catch (err) {
//       alert("❌ Build request failed: " + err.message);
//     }
//   };

//   const handleMenuToggle = filename => {
//     if (expandedMenu === filename) {
//       setExpandedMenu(null);
//     } else {
//       const btn = menuButtonRefs.current[filename];
//       if (btn) {
//         const rect = btn.getBoundingClientRect();
//         setMenuPosition({
//           top: rect.bottom + window.scrollY,
//           right: window.innerWidth - rect.right - window.scrollX
//         });
//       }
//       setExpandedMenu(filename);
//     }
//   };

//   const filteredFiles = uploadedFiles.filter(f =>
//     f.name.toLowerCase().includes(searchQuery.toLowerCase())
//   );

//   return (
//     <div className="layout">
//       <div className="header">🧪 ParaLab</div>

//       <div className="main">
//         <aside className="sidebar">
//           <h3>Task Panel</h3>

//           <div className="custom-file-input-wrapper">
//             <label className="custom-file-button">
//               <input
//                 type="file"
//                 accept=".ipynb"
//                 onChange={handleFileChange}
//                 hidden
//               />
//               Choose File
//             </label>
//             <span className="custom-file-filename">{fileNameDisplay}</span>
//           </div>

//           <input
//             className="search-bar"
//             type="text"
//             placeholder="🔍 Search uploaded files"
//             value={searchQuery}
//             onChange={e => setSearchQuery(e.target.value)}
//           />

//           <div className="file-preview">
//             <strong>📂 Uploaded Files:</strong>
//             <ul>
//               {filteredFiles.map((f, i) => (
//                 <li key={i} className="file-item">
//                   <span className="file-name">{f.name}</span>
//                   <div className="file-buttons">
//                     <button onClick={() => handleAnalyze(f)}>Analyze</button>
//                     <button onClick={() => handleDelete(f.name)}>Delete</button>
//                   </div>
//                 </li>
//               ))}
//             </ul>
//           </div>

//           {Object.keys(analysisResults).length > 0 && (
//             <div className="file-preview">
//               <strong>🧾 Analyzed Files:</strong>
//               {Object.entries(analysisResults).map(([filename, data]) => (
//                 <div key={filename} className="file-item">
//                   <span className="file-name">{filename}</span>
//                   <button
//                     ref={el => (menuButtonRefs.current[filename] = el)}
//                     className="more-button"
//                     onClick={() => handleMenuToggle(filename)}
//                   >
//                     ⋮
//                   </button>
//                   {expandedMenu === filename && (
//                     <div
//                       className="more-menu"
//                       style={{ top: menuPosition.top, right: menuPosition.right }}
//                     >
//                       <button
//                         onClick={() => {
//                           setShowCodeType({ filename, type: "parallel" });
//                           setShowAnalysisResults(true);
//                           setShowFullCode(true);
//                           setExpandedMenu(null);
//                         }}
//                       >
//                         Show Parallel
//                       </button>
//                       <button onClick={() => handleDownload("parallel", filename)}>
//                         Download Parallel
//                       </button>
//                       <button
//                         onClick={() => {
//                           setShowCodeType({ filename, type: "non_parallel" });
//                           setShowAnalysisResults(true);
//                           setShowFullCode(true);
//                           setExpandedMenu(null);
//                         }}
//                       >
//                         Show Non-Parallel
//                       </button>
//                       <button onClick={() => handleDownload("non_parallel", filename)}>
//                         Download Non-Parallel
//                       </button>
//                       <button onClick={() => setExpandedMenu(null)}>Hide</button>
//                     </div>
//                   )}
//                 </div>
//               ))}
//             </div>
//           )}
//         </aside>

//         <main className="content">
//           <p>Please upload and analyze your Jupyter Notebook files.</p>

//           {showCodeType && (
//             <>
//               <div className="card">
//                 <div className="card-header">
//                   <h3>🧪 Analysis: {showCodeType.filename}</h3>
//                   <button onClick={() => setShowAnalysisResults(prev => !prev)}>
//                     {showAnalysisResults ? "Hide" : "Show"}
//                   </button>
//                 </div>
//                 {showAnalysisResults && (
//                   <div className="card-body">
//                     {analysisResults[showCodeType.filename]?.results.map((func, idx) => {
//                       const key = `${func.function}_${idx}`;
//                       const isExpanded = expandedDetails[key];
//                       return (
//                         <div key={idx} className="result-item">
//                           <strong
//                             style={{
//                               color: func.parallelizable
//                                 ? 'green'
//                                 : func.error
//                                 ? 'orange'
//                                 : 'red'
//                             }}
//                           >
//                             {func.parallelizable
//                               ? '✅'
//                               : func.error
//                               ? '⚠️'
//                               : '❌'}{' '}
//                             {func.function} (Cell {func.cell_index})
//                           </strong>
//                           {func.parallelizable && (
//                             <div className="detail-block">
//                               <button
//                                 className="toggle-button"
//                                 onClick={() => toggleDetail(func.function, idx)}
//                               >
//                                 {isExpanded ? 'Hide Details' : 'Show Details'}
//                               </button>
//                               <button
//                                 className="toggle-button"
//                                 style={{ backgroundColor: '#f57c00', marginLeft: 8 }}
//                                 onClick={() => handleBuildContainer(showCodeType.filename, func)}
//                               >
//                                 🚢 Build Container
//                               </button>
//                               {isExpanded && (
//                                 <div className="detail-content">
//                                   {func.details.map((d, i) => (
//                                     <pre key={i}>
//                                       ➤ [Code {d.index}] Score: {d.score}
//                                       {'\n'}
//                                       {d.code}
//                                     </pre>
//                                   ))}
//                                 </div>
//                               )}
//                             </div>
//                           )}
//                           {func.error && (
//                             <div className="detail-block">
//                               <button
//                                 className="toggle-button"
//                                 onClick={() => toggleDetail(func.function, idx)}
//                               >
//                                 {isExpanded ? 'Hide Error' : 'Show Error'}
//                               </button>
//                               {isExpanded && (
//                                 <div className="detail-content">
//                                   <pre style={{ color: 'red' }}>{func.error}</pre>
//                                 </div>
//                               )}
//                             </div>
//                           )}
//                         </div>
//                       );
//                     })}
//                   </div>
//                 )}
//               </div>

//               <div className="card">
//                 <div className="card-header">
//                   <h3>
//                     {showCodeType.type === 'parallel'
//                       ? '📘 Parallel Code'
//                       : '📕 Non-Parallel Code'}
//                   </h3>
//                   <button onClick={() => setShowFullCode(prev => !prev)}>
//                     {showFullCode ? 'Hide Code' : 'Show Code'}
//                   </button>
//                 </div>
//                 {showFullCode && (
//                   <div className="card-body">
//                     <pre>
//                       {(showCodeType.type === 'parallel'
//                         ? analysisResults[showCodeType.filename]?.parallel_full_code
//                         : analysisResults[showCodeType.filename]?.non_parallel_full_code
//                       )?.join('\n')}
//                     </pre>
//                   </div>
//                 )}
//               </div>
//             </>
//           )}
//         </main>
//       </div>
//     </div>
//   );
// }

// export default App;



//最新
import React, { useState, useRef } from 'react';
import './App.css';

function App() {
  const [uploadedFiles, setUploadedFiles] = useState([]);
  const [fileNameDisplay, setFileNameDisplay] = useState('No file chosen');
  const [searchQuery, setSearchQuery] = useState("");
  const [analysisResults, setAnalysisResults] = useState({});
  const [showCodeType, setShowCodeType] = useState(null);
  const [showAnalysisResults, setShowAnalysisResults] = useState(true);
  const [showFullCode, setShowFullCode] = useState(true);
  const [expandedDetails, setExpandedDetails] = useState({});
  const [expandedMenu, setExpandedMenu] = useState(null);
  const [menuPosition, setMenuPosition] = useState({ top: 0, right: 0 });
  const menuButtonRefs = useRef({});

  const toggleDetail = (funcName, index) => {
    const key = `${funcName}_${index}`;
    setExpandedDetails(prev => ({
      ...prev,
      [key]: !prev[key]
    }));
  };

  const handleFileChange = e => {
    const file = e.target.files[0];
    e.target.value = null;
    if (!file) {
      setFileNameDisplay('No file chosen');
      return;
    }
    if (!file.name.endsWith('.ipynb')) {
      alert('❌ Please select a .ipynb file');
      setFileNameDisplay('No file chosen');
      return;
    }
    if (uploadedFiles.some(f => f.name === file.name)) {
      alert('⚠️ This file has already been uploaded!');
      setFileNameDisplay('No file chosen');
      return;
    }
    setUploadedFiles(prev => [...prev, file]);
    setFileNameDisplay(file.name);
  };

  const handleDelete = filename => {
    setUploadedFiles(prev => prev.filter(f => f.name !== filename));
    setAnalysisResults(prev => {
      const copy = { ...prev };
      delete copy[filename];
      return copy;
    });
    setShowCodeType(null);
    setExpandedMenu(null);
    setFileNameDisplay('No file chosen');
  };

  const handleAnalyze = async file => {
    const formData = new FormData();
    formData.append("file", file);
    try {
      const res = await fetch("http://localhost:5000/analyze-upload", {
        method: "POST",
        body: formData
      });
      const result = await res.json();
      if (result.error) {
        alert("❌ Analysis failed: " + result.error);
      } else {
        setAnalysisResults(prev => ({ ...prev, [file.name]: result }));
      }
    } catch (err) {
      alert("❌ Request failed: " + err.message);
    }
  };

  const handleDownload = async (type, filename) => {
    const data = analysisResults[filename];
    const codeBlocks = type === "parallel" ? data.parallel_full_code : data.non_parallel_full_code;
    if (!codeBlocks || codeBlocks.length === 0) {
      alert("⚠️ No code available for download!");
      return;
    }
    try {
      const res = await fetch("http://localhost:5000/download-code", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code_type: type, code_blocks: codeBlocks })
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.error || "Unknown error");
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${filename.replace(/\.ipynb$/, '')}_${type}.ipynb`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      alert("❌ Download failed: " + err.message);
    }
  };

  const handleBuildContainer = async (filename, func) => {
    if (!func.code) {
      alert("❌ Source code for this function was not found");
      return;
    }
    try {
      const res = await fetch("http://localhost:5000/cythonize-container", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code: func.code, func_name: func.function })
      });
      const result = await res.json();
      if (result.status === "ok") {
        alert("🚀 Docker container build succeeded!\n" + result.message);
      } else {
        alert("❌ Build failed: " + result.error);
      }
    } catch (err) {
      alert("❌ Build request failed: " + err.message);
    }
  };

  const handleDownloadCythonSource = async (func) => {
    if (!func.code) {
      alert("❌ No accelerable function source code was found.");
      return;
    }
    try {
      const res = await fetch("http://localhost:5000/cythonize-download", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code: func.code, func_name: func.function })
      });
      if (!res.ok) {
        let err;
        try { err = await res.json(); } catch { err = {}; }
        throw new Error(err.error || "Unknown error");
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${func.function}_cython_src.zip`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      alert("❌ 下Failed to download the source code package: " + err.message);
    }
  };

  const handleMenuToggle = filename => {
    if (expandedMenu === filename) {
      setExpandedMenu(null);
    } else {
      const btn = menuButtonRefs.current[filename];
      if (btn) {
        const rect = btn.getBoundingClientRect();
        setMenuPosition({
          top: rect.bottom + window.scrollY,
          right: window.innerWidth - rect.right - window.scrollX
        });
      }
      setExpandedMenu(filename);
    }
  };

  const filteredFiles = uploadedFiles.filter(f =>
    f.name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="layout">
      <div className="header">🧪 ParaLab</div>
      <div className="main">
        <aside className="sidebar">
          <h3>Task Panel</h3>
          <div className="custom-file-input-wrapper">
            <label className="custom-file-button">
              <input
                type="file"
                accept=".ipynb"
                onChange={handleFileChange}
                hidden
              />
              Choose File
            </label>
            <span className="custom-file-filename">{fileNameDisplay}</span>
          </div>
          <input
            className="search-bar"
            type="text"
            placeholder="🔍 Search uploaded files"
            value={searchQuery}
            onChange={e => setSearchQuery(e.target.value)}
          />
          <div className="file-preview">
            <strong>📂 Uploaded Files:</strong>
            <ul>
              {filteredFiles.map((f, i) => (
                <li key={i} className="file-item">
                  <span className="file-name">{f.name}</span>
                  <div className="file-buttons">
                    <button onClick={() => handleAnalyze(f)}>Analyze</button>
                    <button onClick={() => handleDelete(f.name)}>Delete</button>
                  </div>
                </li>
              ))}
            </ul>
          </div>
          {Object.keys(analysisResults).length > 0 && (
            <div className="file-preview">
              <strong>🧾 Analyzed Files:</strong>
              {Object.entries(analysisResults).map(([filename, data]) => (
                <div key={filename} className="file-item">
                  <span className="file-name">{filename}</span>
                  <button
                    ref={el => (menuButtonRefs.current[filename] = el)}
                    className="more-button"
                    onClick={() => handleMenuToggle(filename)}
                  >
                    ⋮
                  </button>
                  {expandedMenu === filename && (
                    <div
                      className="more-menu"
                      style={{ top: menuPosition.top, right: menuPosition.right }}
                    >
                      <button
                        onClick={() => {
                          setShowCodeType({ filename, type: "parallel" });
                          setShowAnalysisResults(true);
                          setShowFullCode(true);
                          setExpandedMenu(null);
                        }}
                      >
                        Show Parallel
                      </button>
                      <button onClick={() => handleDownload("parallel", filename)}>
                        Download Parallel
                      </button>
                      <button
                        onClick={() => {
                          setShowCodeType({ filename, type: "non_parallel" });
                          setShowAnalysisResults(true);
                          setShowFullCode(true);
                          setExpandedMenu(null);
                        }}
                      >
                        Show Non-Parallel
                      </button>
                      <button onClick={() => handleDownload("non_parallel", filename)}>
                        Download Non-Parallel
                      </button>
                      <button onClick={() => setExpandedMenu(null)}>Hide</button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </aside>
        <main className="content">
          <p>Please upload and analyze your Jupyter Notebook files.</p>
          {showCodeType && (
            <>
              <div className="card">
                <div className="card-header">
                  <h3>🧪 Analysis: {showCodeType.filename}</h3>
                  <button onClick={() => setShowAnalysisResults(prev => !prev)}>
                    {showAnalysisResults ? "Hide" : "Show"}
                  </button>
                </div>
                {showAnalysisResults && (
                  <div className="card-body">
                    {analysisResults[showCodeType.filename]?.results.map((func, idx) => {
                      const key = `${func.function}_${idx}`;
                      const isExpanded = expandedDetails[key];
                      return (
                        <div key={idx} className="result-item">
                          <strong
                            style={{
                              color: func.parallelizable
                                ? 'green'
                                : func.error
                                ? 'orange'
                                : 'red'
                            }}
                          >
                            {func.parallelizable
                              ? '✅'
                              : func.error
                              ? '⚠️'
                              : '❌'}{' '}
                            {func.function} (Cell {func.cell_index})
                          </strong>
                          {func.parallelizable && (
                            <div className="detail-block">
                              <button
                                className="toggle-button"
                                onClick={() => toggleDetail(func.function, idx)}
                              >
                                {isExpanded ? 'Hide Details' : 'Show Details'}
                              </button>
                              {/* Build Container 按钮 */}
                              <button
                                className="toggle-button"
                                style={{ backgroundColor: '#f57c00', marginLeft: 8 }}
                                onClick={() => handleBuildContainer(showCodeType.filename, func)}
                              >
                                🚢 Build Container
                              </button>
                              {/* Download Cython Source 按钮 */}
                              <button
                                className="toggle-button"
                                style={{ backgroundColor: '#1976d2', marginLeft: 8 }}
                                onClick={() => handleDownloadCythonSource(func)}
                              >
                                ⬇️ Download Cython Source
                              </button>
                              {isExpanded && (
                                <div className="detail-content">
                                  {func.details.map((d, i) => (
                                    <pre key={i}>
                                      ➤ [Code {d.index}] Score: {d.score}
                                      {'\n'}
                                      {d.code}
                                    </pre>
                                  ))}
                                </div>
                              )}
                            </div>
                          )}
                          {func.error && (
                            <div className="detail-block">
                              <button
                                className="toggle-button"
                                onClick={() => toggleDetail(func.function, idx)}
                              >
                                {isExpanded ? 'Hide Error' : 'Show Error'}
                              </button>
                              {isExpanded && (
                                <div className="detail-content">
                                  <pre style={{ color: 'red' }}>{func.error}</pre>
                                </div>
                              )}
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
              <div className="card">
                <div className="card-header">
                  <h3>
                    {showCodeType.type === 'parallel'
                      ? '📘 Parallel Code'
                      : '📕 Non-Parallel Code'}
                  </h3>
                  <button onClick={() => setShowFullCode(prev => !prev)}>
                    {showFullCode ? 'Hide Code' : 'Show Code'}
                  </button>
                </div>
                {showFullCode && (
                  <div className="card-body">
                    <pre>
                      {(showCodeType.type === 'parallel'
                        ? analysisResults[showCodeType.filename]?.parallel_full_code
                        : analysisResults[showCodeType.filename]?.non_parallel_full_code
                      )?.join('\n')}
                    </pre>
                  </div>
                )}
              </div>
            </>
          )}
        </main>
      </div>
    </div>
  );
}

export default App;
