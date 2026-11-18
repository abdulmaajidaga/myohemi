"""
Is the measured elbow flexion above MyoSuite's 130 deg cap real?

    python -m myohemi.analysis.elbow_limit_check      # -> output/angles/elbow_check.csv

Model-free (stage-3 landmarks). Per trial, at peak flexion: the 3D angle and the
ISB flexion component (perpendicular to the epicondyle axis), the carrying
angle, the peak recomputed with MEASURED ELB_M where visible, the shoulder-
centre uncertainty, and segment-length changes rest -> peak (skin artefact).

Result (2026-11-18): 29/75 trials exceed 130 deg (ISB flexion; max 147.8). In
every one ELB_M was measured near the peak and gives the same value; shoulder
uncertainty is 0.8 deg; after subtracting a worst-case artefact bound (median
3.6, p90 9.4 deg) 19/75 trials from 9 subjects still exceed 130 deg.
"""
import os, json, numpy as np, pandas as pd
from collections import defaultdict
from myohemi.data.audit import list_trials, read_raw
from myohemi.data.preprocess import rebuild_marker
from myohemi.kinematics.landmark_angles import subject_gh


def main():
    U=lambda v: v/np.linalg.norm(v,axis=-1,keepdims=True)
    ang=lambda a,b: np.degrees(np.arccos(np.clip(np.sum(a*b,-1),-1,1)))
    ph={}; [ph.update(json.load(open(f'data/phase_indices/{g}_phase_indices.json'))) for g in ('healthy','stroke')]
    by=defaultdict(list)
    for g,folder,p in list_trials():
        if folder=='': by[(g,os.path.basename(p).split('_')[0])].append(p)
    rows=[]
    for (g,s),paths in sorted(by.items()):
        Ms,names,vis=[],[],[]
        for p in paths:
            M=read_raw(p)
            try: _,reb,info=rebuild_marker(M)
            except ValueError: continue
            vis.append(~reb); M['ELB_M_meas']=M['ELB_M'].copy(); M['ELB_M']=info['pred']; Ms.append(M); names.append(os.path.basename(p)[:-4])
        if not Ms: continue
        ghs,gi=subject_gh(Ms)
        for M,gh,t,v in zip(Ms,ghs,names,vis):
            i0=ph[t+'.csv'][0]
            ejc=0.5*(M['ELB_L']+M['ELB_M']); wjc=0.5*(M['WRA']+M['WRB'])
            hum=U(ejc-gh); fore=U(wjc-ejc)
            a3d=ang(hum,fore)
            # ISB-style: forearm in humerus frame; flexion = angle in plane perpendicular to the epicondyle axis
            Yh=-hum; epi=U(M['ELB_M']-M['ELB_L']); Xh=U(np.cross(Yh,-epi)); Zh=np.cross(Xh,Yh)
            f=np.stack([np.sum(fore*Xh,1),np.sum(fore*Yh,1),np.sum(fore*Zh,1)],1)
            flex=np.degrees(np.arctan2(f[:,0],-f[:,1]))          # 0 when forearm continues the humerus, + anterior
            carry=np.degrees(np.arcsin(np.clip(f[:,2],-1,1)))     # out of the flexion plane
            k=int(np.argmax(a3d))
            # measured-only ELB_M at peak (if visible near peak)
            win=np.arange(max(k-20,0),min(k+20,len(a3d)))
            vm=win[v[win]]
            a_meas=np.nan
            if len(vm):
                ejm=0.5*(M['ELB_L'][vm]+M['ELB_M_meas'][vm]); a_meas=ang(U(ejm-gh[vm]),U(wjc[vm]-ejm)).max()
            # GH sensitivity: shift GH by the subject's LOO spread in the worst direction (along humerus-perp)
            sp=gi['gh_loo_spread_mm'] if np.isfinite(gi['gh_loo_spread_mm']) else 0
            L=lambda x: np.linalg.norm(x,axis=1)
            rows.append(dict(group=g,subject=s,trial=t,peak_3d=a3d[k],peak_isb_flex=flex.max(),carry_at_peak=carry[k],
                elb_m_measured_near_peak=len(vm)>0, peak_3d_measured_elbm=a_meas,
                gh_sens_deg=np.degrees(np.arctan(sp/np.median(L(ejc-gh)))),
                epi_width_change_mm=L(M['ELB_M_meas']-M['ELB_L'])[v].max()-L(M['ELB_M_meas']-M['ELB_L'])[v].min() if v.sum() else np.nan,
                forearm_len_rest=np.median(L(wjc-ejc)[:i0]), forearm_len_peak=L(wjc-ejc)[k],
                humerus_len_rest=np.median(L(ejc-gh)[:i0]), humerus_len_peak=L(ejc-gh)[k]))
    r=pd.DataFrame(rows); r.round(2).to_csv('output/angles/elbow_check.csv',index=False)
    hi=r[r.peak_3d>130]
    print(f'trials with 3D peak > 130: {len(hi)}/{len(r)}')
    print(f'  ISB flexion component > 130: {(r.peak_isb_flex>130).sum()}/{len(r)}  (median peak {r.peak_isb_flex.median():.1f}, max {r.peak_isb_flex.max():.1f})')
    print(f'  carrying (out-of-plane) angle at peak: median {r.carry_at_peak.median():.1f} deg')
    m=hi[hi.elb_m_measured_near_peak]
    print(f'  of the >130 trials, ELB_M actually measured near the peak in {len(m)}; peak with measured ELB_M: median {m.peak_3d_measured_elbm.median():.1f} (vs rebuilt {m.peak_3d.median():.1f}); still >130 in {(m.peak_3d_measured_elbm>130).sum()}')
    print(f'  shoulder-centre uncertainty -> humerus axis: median {r.gh_sens_deg.median():.1f} deg, max {r.gh_sens_deg.max():.1f}')
    print(f'  forearm EJC-WJC length rest -> peak: median change {np.median(r.forearm_len_peak-r.forearm_len_rest):+.1f} mm (range {np.min(r.forearm_len_peak-r.forearm_len_rest):+.0f}..{np.max(r.forearm_len_peak-r.forearm_len_rest):+.0f})')
    print(f'  humerus GH-EJC length rest -> peak: median change {np.median(r.humerus_len_peak-r.humerus_len_rest):+.1f} mm (range {np.min(r.humerus_len_peak-r.humerus_len_rest):+.0f}..{np.max(r.humerus_len_peak-r.humerus_len_rest):+.0f})')
    print(f'  measured epicondyle width varies within a trial by median {r.epi_width_change_mm.median():.1f} mm (max {r.epi_width_change_mm.max():.1f})')
    print('\nper group: ISB-flexion peak, median of subject medians:', r.groupby(['group','subject']).peak_isb_flex.median().groupby(level=0).median().round(1).to_dict())


if __name__ == "__main__":
    main()
