const { app, BrowserWindow, Menu, ipcMain, protocol, net, session }=require('electron');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const fs=require('node:fs');
app.setName('Red Starbase');
app.setAppUserModelId('RedStarbase.Afterglow');
app.commandLine.appendSwitch('force_high_performance_gpu');
protocol.registerSchemesAsPrivileged([{scheme:'starbase',privileges:{standard:true,secure:true,supportFetchAPI:true,stream:true,corsEnabled:true}}]);
const root=path.join(__dirname,'web');
const home='starbase://sol/index.html';
function data(key,defaultValue){
  try{return JSON.parse(fs.readFileSync(path.join(app.getPath('userData'),key),'utf8'));}
  catch{return defaultValue;}
}
if(!app.requestSingleInstanceLock())app.quit();
let win;
app.on('second-instance',()=>{if(win){if(win.isMinimized())win.restore();win.focus();}});
app.whenReady().then(()=>{
  protocol.handle('starbase',request=>{
    const url=new URL(request.url);
    const file=path.resolve(root,'.'+decodeURIComponent(url.pathname));
    if(url.host!=='sol'|| !file.startsWith(root+path.sep) || request.method!=='GET')return new Response('',{status:404});
    return net.fetch(pathToFileURL(file).href,{headers:request.headers});
  });
  Menu.setApplicationMenu(null);
  session.defaultSession.setPermissionRequestHandler((_,permission,cb)=>cb(permission==='pointerLock'||permission==='fullscreen'));
  win=new BrowserWindow({
    width:1440,height:900,minWidth:960,minHeight:600,show:false,
    fullscreen:!!data('fullscreen.json',false),autoHideMenuBar:true,backgroundColor:'#061923',
    title:'RED STARBASE',icon:path.join(__dirname,'starbase.ico'),
    webPreferences:{preload:path.join(__dirname,'preload.cjs'),devTools:false,sandbox:true,contextIsolation:true,nodeIntegration:false}
  });
  win.webContents.setWindowOpenHandler(()=>({action:'deny'}));
  win.webContents.on('will-navigate',(e,url)=>{if(url!==home)e.preventDefault();});
  const fullscreen=()=>{
    const full=!win.isFullScreen();
    win.setFullScreen(full);
    fs.promises.writeFile(path.join(app.getPath('userData'),'fullscreen.json'),JSON.stringify(full)).catch(()=>{});
  };
  win.webContents.on('before-input-event',(event,input)=>{
    if(input.type==='keyDown'&&!input.isAutoRepeat&&(input.key==='F11'||(input.alt&&input.key==='Enter'))){
      event.preventDefault();fullscreen();
    }
  });
  ipcMain.handle('photo',async(e,png)=>{
    if(e.sender!==win.webContents || !(png instanceof Uint8Array) || png.byteLength>96*1024*1024)throw Error('Invalid image');
    const data=Buffer.from(png);
    if(data.readUInt32BE(0)!==0x89504e47)throw Error('Expected PNG');
    const photos=path.join(app.getPath('pictures'),'Red Starbase');
    await fs.promises.mkdir(photos,{recursive:true});
    const file='RD06-'+new Date().toISOString().replace(/[:.]/g,'-')+'.png';
    await fs.promises.writeFile(path.join(photos,file),data,{flag:'wx'});
    return file;
  });
  ipcMain.on('fullscreen',fullscreen);
  ipcMain.on('quit',()=>app.quit());
  win.once('ready-to-show',()=>win.show());
  win.loadURL(home);
});
app.on('window-all-closed',()=>app.quit());
