// ---------------------------------------------------------------------------
//  occt-webgl-viewer.js
//
//  Post-JS glue for the Emscripten module (attached through --extern-post-js).
//  Its responsibilities:
//    * create/lock the WebGL 2.0 context of the <canvas id="occViewerCanvas">;
//    * instantiate the WASM module produced from WasmOcctView.cpp;
//    * redirect OCCT message stream (std::cout via Module.print) to the HTML log;
//    * publish window.OccViewer / window.OccViewerReady for the page script.
// ---------------------------------------------------------------------------
(function () {
  'use strict';

  function log(text) {
    if (window.OccConsole) { window.OccConsole.log(text); } else { console.log(text); }
  }
  function logErr(text) {
    if (window.OccConsole) { window.OccConsole.log(text, 'err'); } else { console.warn(text); }
  }
  function fail(message) {
    logErr(message);
    var overlayMsg = document.getElementById('overlayMsg');
    var spinner = document.querySelector('#overlay .spinner');
    if (spinner) { spinner.style.display = 'none'; }
    if (overlayMsg) {
      overlayMsg.className = 'err';
      overlayMsg.textContent = message;
    }
    if (window.OccConsole) { window.OccConsole.status('失败', 'err'); }
  }

  // --- WebGL context ------------------------------------------------------
  // The context is created here with explicit attributes, so that the
  // Emscripten runtime reuses it instead of creating a new one:
  //   alpha:false                 - opaque canvas (no page blending artifacts)
  //   preserveDrawingBuffer:true  - allows screen grabbing / stable frames
  //   antialias:false             - OCCT implements MSAA on its own (FXAA/MSAA)
  var canvas = document.getElementById('occViewerCanvas');
  var glAttribs = { alpha: false, depth: true, stencil: true, antialias: false, preserveDrawingBuffer: true };
  var gl = null;
  try {
    gl = canvas.getContext('webgl2', glAttribs);
  } catch (e) { gl = null; }
  if (!gl) {
    fail('当前浏览器不支持 WebGL 2.0，无法运行该示例。请使用最新版 Chrome / Edge / Firefox。');
    window.occViewerReady = Promise.reject(new Error('WebGL 2.0 is not available'));
    return;
  }

  var moduleConfig = {
    canvas: canvas,
    print: function (text) { log(text); },
    printErr: function (text) { logErr(text); },
    onAbort: function (what) {
      fail('WebAssembly 运行中止: ' + what);
    },
    locateFile: function (path) { return path; },
    // The viewer has no continuous rendering loop - it redraws on demand.
    noInitialRun: false
  };

  var bootPromise = createOccViewerModule(moduleConfig).then(function (Module) {
    window.OccViewerModule = Module;

    // Bindings created by EMSCRIPTEN_BINDINGS() live on the Module object.
    //
    // IMPORTANT: never cache Module.HEAPU8 here. Emscripten replaces the typed
    // array (and detaches the old ArrayBuffer) whenever the WASM heap grows.
    // A large STEP/IGES import grows the heap, so a cached HEAPU8 would make the
    // *next* file upload fail with:
    //   "Cannot perform %TypedArray%.prototype.set on a detached ... ArrayBuffer".
    // Always read Module.HEAPU8 through a fresh property access after _malloc().
    function writeBytesToHeap (theBytes) {
      var aPtr = Module._malloc (theBytes.length);
      if (!aPtr) {
        throw new Error ('WASM 内存分配失败，无法加载 ' + theBytes.length + ' 字节');
      }
      Module.HEAPU8.set (theBytes, aPtr);
      return aPtr;
    }

    var viewer = {
      _malloc: Module._malloc,
      _free: Module._free,
      writeBytes: writeBytesToHeap,
      openFromMemory: Module.openFromMemory,
      openBRepFromMemory: Module.openBRepFromMemory,
      openFromUrl: Module.openFromUrl,
      removeObject: Module.removeObject,
      removeAllObjects: Module.removeAllObjects,
      eraseObject: Module.eraseObject,
      displayObject: Module.displayObject,
      displayGround: Module.displayGround,
      fitAllObjects: Module.fitAllObjects,
      setCubemapBackground: Module.setCubemapBackground,
      setBackgroundColor: Module.setBackgroundColor,
      setWireframe: Module.setWireframe,
      nbObjects: Module.nbObjects
    };
    window.OccViewer = viewer;

    // The layout may have been finalised while the WASM module was being
    // instantiated - ask OCCT to re-read the canvas size before the first frame.
    window.dispatchEvent(new Event('resize'));

    // No model is loaded by default. The viewer starts empty; the user picks
    // a local file or one of the built-in samples. The ground plane is created
    // on first successful load (see loadFile / sampleSelect in index.html).
    var btnGround = document.getElementById('btnGround');
    if (btnGround) { btnGround.setAttribute('aria-pressed', 'false'); }
    log('查看器已就绪，当前为空场景。请选择文件或示例模型开始。');

    return viewer;
  }).catch(function (err) {
    fail('模块加载失败: ' + (err && err.message ? err.message : err));
    throw err;
  });

  window.occViewerReady = bootPromise;
})();
