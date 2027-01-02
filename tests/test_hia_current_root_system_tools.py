"""Finite real-file controls, with fixture-only owner/path projections.

No system tool is executed or modified. Temporary files have real two-link
inodes; only fixture owner fields are projected to root. These unit controls
do not qualify real system tools, an installation, or an execution policy.
"""
from __future__ import annotations
import errno
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest import mock
from tools import hia_current_release_source_view as v

class RootSystemToolControls(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='hia-root-tool-controls-');self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name);self.root=self.base/'root';self.root.mkdir(mode=0o755)
        (self.root/'usr').mkdir(mode=0o755);(self.root/'usr/bin').mkdir(mode=0o755)
        self.parents=(self.root,self.root/'usr',self.root/'usr/bin')
        self.paths={role:self.parents[-1]/role for role in ('git','strace')}
        self.body={role:(role.encode()+b'-complete\0')*100003 for role in self.paths};self.aliases={}
        for role,path in self.paths.items():
            path.write_bytes(self.body[role]);path.chmod(0o755)
            alias=self.base/(role+'-second-link');os.link(path,alias);self.aliases[role]=alias
        self.real_physical=v.physical
        self.identities={(p.stat().st_dev,p.stat().st_ino) for p in (*self.parents,*self.paths.values())}
        def projected(info):
            value=self.real_physical(info)
            if (info.st_dev,info.st_ino) in self.identities:value['st_uid']=value['st_gid']=0
            return value
        self.enterContext(mock.patch.object(v,'ROOT_SYSTEM_TOOL_PATHS',{k:str(p) for k,p in self.paths.items()}))
        self.enterContext(mock.patch.object(v,'ROOT_SYSTEM_TOOL_PARENTS',tuple(map(str,self.parents))))
        self.enterContext(mock.patch.object(v,'physical',projected))
        self.refs={role:v.pin(self.body[role],path) for role,path in self.paths.items()}

    def capture(self,role='git'):
        cap=v.Capture();self.assertEqual(cap.pinned_tool(role,self.refs[role]),self.body[role]);return cap

    def test_two_explicit_roles_full_bytes_and_parent_native9(self):
        cap=v.Capture()
        for role in self.paths:
            self.assertEqual(cap.pinned_tool(role,self.refs[role]),self.body[role])
            record=cap.records[str(self.paths[role])]
            self.assertEqual(record['physical']['st_nlink'],2)
            self.assertEqual(record['system_tool_origin']['role'],role)
            self.assertEqual(set(record['system_tool_origin']['parents']),set(map(str,self.parents)))
        cap.close()

    def test_private_single_link_tool_keeps_original_record_shape(self):
        p=self.base/'python';p.write_bytes(b'private single-link');p.chmod(0o700)
        ref=v.pin(p.read_bytes(),p);cap=v.Capture()
        self.assertEqual(cap.pinned_tool('python',ref),p.read_bytes());cap.close()
        self.assertEqual(set(cap.records[str(p)]),{'path','bytes','sha256','physical'});self.assertEqual(cap.system_tools,{})

    def test_default_private_read_and_pinned_still_reject_admitted_tool(self):
        cap=self.capture()
        for call in (lambda:cap.read(self.paths['git']),lambda:cap.pinned(self.refs['git'])):
            with self.assertRaisesRegex(ValueError,'bounded private regular'):call()
        cap.close()

    def test_private_hardlink_cannot_select_a_system_role(self):
        p=self.base/'source';p.write_bytes(b'source');p.chmod(0o755);os.link(p,self.base/'source-alias')
        for role in ('git','strace','python','recipe','receipt'):
            with self.subTest(role=role),self.assertRaises(ValueError):v.Capture().pinned_tool(role,v.pin(p.read_bytes(),p))

    def test_role_path_mismatch_and_unknown_role_refused(self):
        for role in ('strace','python','Git','git.extra','',None):
            with self.subTest(role=role),self.assertRaises(ValueError):v.Capture().pinned_tool(role,self.refs['git'])

    def test_wrong_complete_digest_refused_and_binding_retained(self):
        ref={**self.refs['git'],'sha256':'0'*64};cap=v.Capture()
        with self.assertRaisesRegex(ValueError,'complete system-tool bytes'):cap.pinned_tool('git',ref)
        self.assertIn(str(self.paths['git']),cap.system_tools)
        with self.assertRaises(ValueError):cap.close()

    def test_closed_pin_and_original_bounds_retained(self):
        cases=[{**self.refs['git'],'extra':True},{**self.refs['git'],'bytes':False},{**self.refs['git'],'bytes':0},
            {**self.refs['git'],'bytes':(64<<20)+1},{**self.refs['git'],'sha256':'x'*64}]
        for ref in cases:
            with self.subTest(ref=ref),self.assertRaises(ValueError):v.Capture().pinned_tool('git',ref)

    def test_root_tool_metadata_all_closed_rejections(self):
        before=v.physical(self.paths['git'].lstat())
        for field,value in [('st_uid',1000),('st_gid',1000),('st_nlink',1),('st_nlink',3),
            ('st_size',before['st_size']-1),('st_mode',stat.S_IFREG|0o775),('st_mode',stat.S_IFREG|0o4755),
            ('st_mode',stat.S_IFDIR|0o755),('st_mode',stat.S_IFLNK|0o755)]:
            with self.subTest(field=field,value=value),self.assertRaises(ValueError):
                v.root_system_tool_shape('git',self.refs['git'],{**before,field:value})

    def test_parent_metadata_and_membership_rejections(self):
        p=self.parents[0];before=v.physical(p.lstat())
        for field,value in [('st_uid',1000),('st_gid',1000),('st_mode',stat.S_IFDIR|0o775),
            ('st_mode',stat.S_IFLNK|0o755),('st_mode',stat.S_IFREG|0o755)]:
            with self.subTest(field=field,value=value),self.assertRaises(ValueError):v.root_system_tool_parent(p,{**before,field:value})
        with self.assertRaises(ValueError):v.root_system_tool_parent(self.base,before)

    def test_link_removed_cannot_fall_back_to_private_after_admission(self):
        cap=self.capture();self.aliases['git'].unlink()
        with self.assertRaises(ValueError):cap.close()

    def test_extra_link_after_admission_is_refused(self):
        cap=self.capture();os.link(self.paths['git'],self.base/'third-link')
        with self.assertRaises(ValueError):cap.close()

    def test_write_through_original_other_link_is_refused(self):
        cap=self.capture()
        with self.aliases['git'].open('r+b') as f:f.write(b'X')
        with self.assertRaises(ValueError):cap.close()

    def test_same_bytes_replacement_retains_no_old_identity(self):
        cap=self.capture();p=self.base/'replacement';p.write_bytes(self.body['git']);p.chmod(0o755)
        os.link(p,self.base/'replacement-alias');self.identities.add((p.stat().st_dev,p.stat().st_ino));p.replace(self.paths['git'])
        with self.assertRaises(ValueError):cap.close()

    def test_symlink_leaf_is_refused_before_read(self):
        self.paths['git'].unlink();self.paths['git'].symlink_to(self.aliases['git'])
        with self.assertRaises(ValueError):v.Capture().pinned_tool('git',self.refs['git'])

    def test_symlink_parent_is_refused_before_read(self):
        original=self.parents[-1];moved=self.root/'moved';original.rename(moved);original.symlink_to(moved,target_is_directory=True)
        with self.assertRaises(ValueError):v.Capture().pinned_tool('git',self.refs['git'])

    def test_parent_mode_change_after_admission_is_refused(self):
        cap=self.capture();self.parents[-1].chmod(0o775)
        with self.assertRaises(ValueError):cap.close()

    def test_full_read_mutation_is_rejected_before_success(self):
        real_read=os.read;changed=False
        def mutate(fd,n):
            nonlocal changed
            raw=real_read(fd,n)
            if raw and not changed:
                changed=True
                with self.aliases['git'].open('r+b') as f:f.seek(5);f.write(b'X')
            return raw
        with mock.patch.object(v.os,'read',side_effect=mutate),self.assertRaises(ValueError):
            v.Capture().pinned_tool('git',self.refs['git'])

    def test_close_checks_both_tools_and_private_even_after_first_failure(self):
        cap=self.capture();cap.pinned_tool('strace',self.refs['strace'])
        p=self.base/'private';p.write_bytes(b'original');cap.read(p)
        self.aliases['git'].unlink();self.aliases['strace'].unlink();p.write_bytes(b'changed')
        with self.assertRaises(ValueError) as error:cap.close()
        failures=error.exception.args[0]['input_closure'];self.assertEqual(len(failures),3)
        self.assertEqual([x.get('system_tool') for x in failures[:2]],[str(self.paths['git']),str(self.paths['strace'])])
        self.assertEqual(failures[2]['path'],str(p))

    def test_open_failure_closes_every_already_opened_parent(self):
        real_open,real_close=os.open,os.close;opened=[];closed=[]
        def op(path,flags,*args,**kwargs):
            if str(path)=='git':raise OSError(errno.EIO,'fixture file open')
            fd=real_open(path,flags,*args,**kwargs);opened.append(fd);return fd
        def cl(fd):closed.append(fd);return real_close(fd)
        with mock.patch.object(v.os,'open',side_effect=op),mock.patch.object(v.os,'close',side_effect=cl):
            with self.assertRaises(OSError):v.Capture().pinned_tool('git',self.refs['git'])
        self.assertEqual(len(opened),3);self.assertCountEqual(closed,opened)

    def test_parent_fstat_failure_still_closes_original_descriptor(self):
        real_open,real_close,real_stat=os.open,os.close,os.fstat;opened=[];closed=[];calls=0
        def op(*args,**kwargs):
            fd=real_open(*args,**kwargs);opened.append(fd);return fd
        def st(fd):
            nonlocal calls
            calls+=1
            if calls==1:raise OSError(errno.EIO,'fixture parent fstat')
            return real_stat(fd)
        def cl(fd):closed.append(fd);return real_close(fd)
        with mock.patch.object(v.os,'open',side_effect=op),mock.patch.object(v.os,'fstat',side_effect=st),mock.patch.object(v.os,'close',side_effect=cl):
            with self.assertRaises(OSError):v.Capture().pinned_tool('git',self.refs['git'])
        self.assertEqual(len(opened),1);self.assertEqual(closed,opened)

    def test_close_error_does_not_skip_remaining_descriptors(self):
        real_close=os.close;closed=[]
        def cl(fd):
            real_close(fd);closed.append(fd)
            if len(closed)==1:raise OSError(errno.EIO,'fixture reported close error')
        with mock.patch.object(v.os,'close',side_effect=cl),self.assertRaisesRegex(ValueError,'system_tool_read_closure'):
            v.Capture().pinned_tool('git',self.refs['git'])
        self.assertEqual(len(closed),4);self.assertEqual(len(set(closed)),4)
        for fd in closed:
            with self.assertRaises(OSError):os.fstat(fd)

    def test_original_reference_and_role_cannot_rebind(self):
        cap=self.capture()
        with self.assertRaises(ValueError):cap.pinned_tool('strace',self.refs['git'])
        with self.assertRaises(ValueError):cap.pinned_tool('git',{**self.refs['git'],'sha256':'a'*64})
        cap.close()

    def test_failed_expected_pin_keeps_other_private_closure(self):
        cap=v.Capture();p=self.base/'input';p.write_bytes(b'complete');cap.read(p)
        with self.assertRaises(ValueError):cap.pinned_tool('git',{**self.refs['git'],'sha256':'0'*64})
        p.write_bytes(b'other')
        with self.assertRaises(ValueError) as error:cap.close()
        self.assertEqual(len(error.exception.args[0]['input_closure']),2)

if __name__=='__main__':unittest.main(verbosity=2)
