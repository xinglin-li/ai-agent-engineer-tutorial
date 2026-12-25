// Runs the code of a day in the reader's own browser: Python compiled to WebAssembly (https://pyodide.org), in a thread of its
// own, so that the page stays alive. The page starts it on the first click on "Run". Nothing that is typed or computed leaves the computer.
import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";

const HOME = "/home/pyodide/tutorial/";
let cell; // the Python function that runs one cell

// Downloads fail now and then. loadPackage only writes that to the console, so we look at what has arrived and ask again.
async function load(py, wanted) {
  const plain = (name) => name.split("/").pop().replace(/-\d.*/, "").toLowerCase().replaceAll("_", "-"); // ".../langchain_core-1.9.5-py3-none-any.whl" and "langchain-core" are the same
  const here = () => Object.keys(py.loadedPackages).map(plain);
  const quiet = { messageCallback() {}, errorCallback() {} };
  let missing = wanted;
  for (let round = 0; round < 3 && missing.length; round++) {
    if (round || !here().includes(plain(missing[0]))) await py.loadPackage(missing, quiet).catch(() => {});
    missing = wanted.filter((name) => !here().includes(plain(name)));
  }
  if (missing.length) throw new Error(`could not download ${missing.map((name) => name.split("/").pop()).join(", ")}`);
}

async function start({ root, folder, files, packages, wheels, unused }) {
  const python = loadPyodide({ packages });
  const contents = files.map(async (name) => {
    const answer = await fetch(root + name);
    if (!answer.ok) throw new Error(`${name}: ${answer.status}`);
    return [name, new Uint8Array(await answer.arrayBuffer())];
  });
  const py = await python;
  for (const [name, bytes] of await Promise.all(contents)) {
    const path = HOME + name;
    py.FS.mkdirTree(path.slice(0, path.lastIndexOf("/")));
    py.FS.writeFile(path, bytes);
  }
  await load(py, packages);
  await load(py, wheels);
  py.FS.mkdirTree(HOME + "days/" + folder);
  const helpers = await (await fetch(new URL("runner.py", import.meta.url))).text();
  py.globals.set("emit", (kind, text) => postMessage({ type: "out", kind, text }));
  py.runPython(helpers, { globals: py.globals });
  cell = py.globals.get("prepare")(HOME, HOME + "days/" + folder, py.toPy(unused));
}

onmessage = async ({ data }) => {
  try {
    if (data.type === "start") await start(data);
    const failed = data.type === "run" ? cell(data.code) : false;
    postMessage({ type: "done", id: data.id, failed });
  } catch (error) {
    postMessage({ type: "broken", id: data.id, text: String(error.message || error) });
  }
};
