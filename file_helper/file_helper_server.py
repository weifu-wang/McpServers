from mcp.server.fastmcp import FastMCP,Context
import os
import json
import shutil
import sys
import re
from pathlib import Path

#===加载配置===
def get_config():
    """加载配置文件，不存在则使用默认值"""
    base_dir = Path(sys.executable).parent if getattr(sys,'frozen',False) else Path(__file__).parent
    cfg_path = base_dir/"file_helper_config.json"
    auto_default =str(Path(sys.executable).parent) if getattr(sys,'frozen',False) else str(Path(__file__).parent)
    defaults = {
        "allowed_folders":[],
        "allow_default_folder": True,
        "default_folder":auto_default,
        "blacklist_folders":[]
    }
    if cfg_path.exists():
        with open(cfg_path,'r',encoding='utf-8') as f:
            data = json.load(f)
        defaults.update(data)
        if not defaults["default_folder"]:
            defaults["default_folder"] = auto_default
    return defaults

CONFIG = get_config()

#===判权限===
def is_allowed(path_str):
    """三机制权限判定：黑名单>白名单>默认根"""
    if not path_str:
        return False
    real = os.path.realpath(path_str)

    def inside(child,parent):
        """child 是否位于parent之内（包含同级）。跨盘无公共前缀的时候返回False"""
        try:
            p = os.path.realpath(parent)
            return os.path.commonpath([child,p]) ==p
        except ValueError:
            return False

    for b in CONFIG["blacklist_folders"]:
        if inside(real,b):
            return False
    for w in CONFIG["allowed_folders"]:
        if inside(real,w):
            return True

    if CONFIG["allow_default_folder"] and CONFIG["default_folder"]:
        if inside(real,CONFIG["default_folder"]):
            return True
    return False        

def deny(reason = "文件路径禁止访问"):
    return{"success":False,"error":f"权限拒绝:{reason}"}

mcp = FastMCP("file_helper")

@mcp.tool()
def debug_config(ctx:Context=None) -> dict:
    """[诊断用]返回当前进程内存中实际生效的CONFIG内容，用于排查权限问题"""
    return {
        "success": True,
        "config": CONFIG,
        "exe_or_script_dir": str(Path(sys.executable).parent if getattr(sys,'frozen',False) else Path(__file__).parent)
    }

#====11个工具===

@mcp.tool()
def list_dir(path:str,ctx:Context) ->dict:
    """列出目录文件夹内容"""
    if not is_allowed(path):
        return deny()
    try:
        items = os.listdir(path)
        return {"success": True,"path":path,"items":items}
    except Exception as e:
        return {"success":False,"error":str(e)}

@mcp.tool()
def read_file(path:str,ctx:Context) -> dict:
    """读取文本文件内容"""
    if not is_allowed(path):
        return deny()
    try:
        with open(path,'r',encoding='utf-8') as f:
            return {"success":True,"path":path,"content":f.read()}
    except Exception as e:
        return {"success":False,"error":str(e)}

@mcp.tool()
def write_file(path:str,content:str,ctx:Context) ->dict:
    """写入文本文件（覆盖）"""
    if not is_allowed(path):
        return deny()
    try:
        os.makedirs(os.path.dirname(path),exist_ok=True)
        with open(path,"w",encoding='utf-8')as f:
            f.write(content)
        return {"success": True,"path":path}
    except Exception as e:
        return{"success":False,"error":str(e)}

@mcp.tool()
def append_file(path:str,content:str,ctx:Context) ->dict:
    """追加内容至文件"""
    if not is_allowed(path):
        return deny()
    try:
        os.makedirs(os.path.dirname(path),exist_ok= True)
        with open(path,"a",encoding= 'utf-8') as f:
            f.write(content)
        return {"success":True,"path":path}
    except Exception as e:
        return {"success":False,"error":str(e)}

@mcp.tool()
def delete_file(path:str,ctx:Context) ->dict:
    """删除文件"""
    if not is_allowed(path):
        return deny()
    try:
        os.remove(path)
        return {"success":True,"path":path}
    except Exception as e:
        return {"success":False,"error":str(e)}

@mcp.tool()
def create_dir(path: str,ctx:Context) ->dict:
    """创建目录（含父目录）"""
    if not is_allowed(path):
        return deny()
    try:
        os.makedirs(path,exist_ok=True)
        return {"success":True,"path":path}
    except Exception as e:
        return {"success":False,"error":str(e)}

@mcp.tool()
def delete_dir(path:str,ctx:Context)-> dict:
    """删除空目录"""
    if not is_allowed(path):
        return deny()
    try:
        os.rmdir(path)
        return {"success":True,"path":path}
    except Exception as e:
        return {"success":False,"error":str(e)}

@mcp.tool()
def copy_file(src:str,dst:str,ctx:Context) -> dict:
    """复制文件"""
    if not (is_allowed(src) and is_allowed(dst)):
        return deny("相关文件夹权限不足")
    try:
        shutil.copy2(src,dst)
        return {"success":True,"src":src,"dst":dst}
    except Exception as e:
        return {"success":False,"error":str(e)}

@mcp.tool()
def move_file(src:str,dst:str,ctx:Context) ->dict:
    """移动/重命名文件"""
    if not (is_allowed(src) and is_allowed(dst)):
        return deny("相关文件夹无权限")
    try:
        shutil.move(src,dst)
        return {"success":True,"src":src,"dst":dst}
    except Exception as e:
        return {"success":False,"error":str(e)}

@mcp.tool()
def get_info(path:str,ctx:Context) ->dict:
    """获取文件/目录信息"""
    if not is_allowed(path):
        return deny()
    try:
        stat = os.stat(path)
        return{
            "success":True,
            "path":path,
            "exists":True,
            "size":stat.st_size,
            "is_dir":os.path.isdir(path),
            "modified":stat.st_mtime
        }
    except FileNotFoundError:
        return{"success":True,"path":path,"exists":False}
    except Exception as e:
        return {"success":False,"error":str(e)}


@mcp.tool()
def find_files(root:str,pattern:str,recursive:bool=True,max_results:int = 200,exclude_dirs:list=None,ctx:Context=None)->dict:
    """按照正则表达式递归查找文件名匹配的文件，返回匹配路径列表（默认排除常见构建目录）"""
    if not is_allowed(root):
        return deny()
    if exclude_dirs is None:
        exclude_dirs = ["Library",".git","obj","Temp","Logs","Builds","Bundles"]
    try:
        regex = re.compile(pattern)
        matches =[]
        truncated = False
        if recursive:
            for dirpath,dirnames,filenames in os.walk(root):
                dirnames[:]= [d for d in dirnames if d not in exclude_dirs]
                for name in filenames:
                    if regex.search(name):
                        matches.append(os.path.join(dirpath,name))
                        if len(matches) >= max_results:
                            truncated = True
                            break
                if truncated:
                    break
        else:
            for name in os.listdir(root):
                full = os.path.join(root,name)
                if os.path.isfile(full) and regex.search(name):
                    matches.append(full)
                    if len(matches) >= max_results:
                        truncated = True
                        break
        return {"success":True,"root":root,"pattern":pattern,"count":len(matches),"truncated":truncated,"matches":matches}
    except Exception as e:
        return {"success":False,"error":str(e)}
    

if __name__ =="__main__":
    mcp.run()