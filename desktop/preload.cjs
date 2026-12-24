const {contextBridge,ipcRenderer}=require('electron');
contextBridge.exposeInMainWorld('desktop',{photo:png=>ipcRenderer.invoke('photo',png),quit:()=>ipcRenderer.send('quit'),fullscreen:()=>ipcRenderer.send('fullscreen')});
