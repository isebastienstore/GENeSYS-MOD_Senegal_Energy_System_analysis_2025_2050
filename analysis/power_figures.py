"""Electricity figures sized for the manuscript, with English labels and vector exports.
Reviewed calculations remain in analyse_senegal.ipynb; rendering never changes them.
"""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

LABELS={'Hydro':'Hydropower','PV':'Solar PV','Wind':'Onshore wind','Gas':'Natural gas','Biogas':'Biogas','Synthetic gas':'Synthetic gas',
        'Oil':'Oil','Coal[Hardcoal]':'Coal','Demand[Final]':'Reference demand',
        'Demand[Industry]':'Industrial heat','Demand[Transport]':'Transport','Demand[Other]':'Other electricity uses',
        'Electrolysis':'Electrolysis','Powerfuel':'Synthetic fuels',
        'Storage[Charge]':'Battery charging','Storage[Discharge]':'Battery discharging'}
PRODUCTION=['Hydro','PV','Wind','Gas','Biogas','Synthetic gas','Oil','Coal[Hardcoal]','Storage[Discharge]']
USES=['Demand[Final]','Demand[Industry]','Demand[Transport]','Electrolysis','Powerfuel','Demand[Other]','Storage[Charge]']
STYLE={'font.family':'DejaVu Sans','font.size':10.5,'axes.titlesize':11,
       'axes.labelsize':10,'xtick.labelsize':9.5,'ytick.labelsize':9.5,
       'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#a6adb6',
       'axes.grid':False,'figure.facecolor':'white','axes.facecolor':'white',
       'savefig.facecolor':'white','pdf.fonttype':42,'ps.fonttype':42}

def _finish(fig,directory,name):
    for extension in ['png','pdf','svg']:
        fig.savefig(directory/f'{name}.{extension}',dpi=300,bbox_inches='tight',pad_inches=.12)
    plt.show()

def _axes(ax,horizontal=False):
    ax.set_axisbelow(True);ax.grid(axis='x' if horizontal else 'y',color='#e7ebef',lw=.7)
    ax.tick_params(length=3,color='#a6adb6')

def _handles(groups,colors):
    return [Patch(facecolor=colors[g],edgecolor='#747b82',linewidth=.35,label=LABELS[g]) for g in groups]

def _paired_figure():
    fig=plt.figure(figsize=(7.8,8.7))
    grid=fig.add_gridspec(6,3,height_ratios=[.32,3.15,.82,.32,3.15,.82],
                          left=.13,right=.98,top=.975,bottom=.025,hspace=.28,wspace=.12)
    return fig,grid

def balance(frames,colors,directory,name,temporal=False,normalized=False):
    if temporal: return _temporal(frames,colors,directory,name,normalized)
    with plt.rc_context(STYLE):
        fig=plt.figure(figsize=(7.8,5.35))
        grid=fig.add_gridspec(4,3,height_ratios=[3.3,.62,.63,.63],left=.1,right=.98,
                             top=.91,bottom=.025,hspace=.12,wspace=.12)
        active=[g for g in PRODUCTION+USES if any(g in f and f[g].abs().max()>1e-8 for f in frames.values())]
        low=min(f.clip(upper=0).sum(axis=1).min() for f in frames.values())*1.08
        high=max(f.clip(lower=0).sum(axis=1).max() for f in frames.values())*1.08
        for j,(scenario,frame) in enumerate(frames.items()):
            ax=fig.add_subplot(grid[0,j]);x=np.array(frame.index,dtype=float)
            pos=np.zeros(len(frame));neg=np.zeros(len(frame))
            for g in active:
                v=frame[g].to_numpy() if g in frame else np.zeros(len(frame))
                ax.bar(x,v,bottom=np.where(v>=0,pos,neg),width=2.3,color=colors[g],edgecolor='white',lw=.25)
                pos+=np.maximum(v,0);neg+=np.minimum(v,0)
            ax.axhline(0,color='#59636d',lw=.8);ax.set_ylim(low,high);_axes(ax)
            ax.set_title(scenario,fontweight='bold');ax.set_xticks(x,[str(int(v)) for v in x],rotation=55,ha='right')
            if j==0:ax.set_ylabel('Electricity (PJ/year)')
            else:ax.tick_params(labelleft=False)
        for row,order in [(2,PRODUCTION),(3,USES)]:
            legend=fig.add_subplot(grid[row,:]);legend.axis('off')
            legend.legend(handles=_handles([g for g in order if g in active],colors),loc='center',
                          ncol=4 if row==2 else 3,fontsize=8.8,frameon=False,columnspacing=1.1,handlelength=1.1)
        _finish(fig,directory,name)

def _temporal(frames,colors,directory,name,normalized):
    with plt.rc_context(STYLE):
        fig,axes=plt.subplots(3,1,figsize=(7.8,6.35),sharex=True,sharey=True)
        active=[g for g in PRODUCTION+USES if any(g in f and f[g].abs().max()>1e-8 for f in frames.values())]
        for ax,(scenario,frame) in zip(axes,frames.items()):
            pos=np.zeros(len(frame));neg=np.zeros(len(frame));x=np.arange(1,len(frame)+1)
            for g in active:
                v=frame[g].to_numpy() if g in frame else np.zeros(len(frame))
                ax.bar(x,v,bottom=np.where(v>=0,pos,neg),width=.93,color=colors[g],linewidth=0)
                pos+=np.maximum(v,0);neg+=np.minimum(v,0)
            ax.axhline(0,color='#65707c',lw=.7);_axes(ax)
            ax.set_title(scenario,loc='left',fontweight='bold',pad=3,fontsize=10)
            ax.set_xlim(.2,120.8);ax.set_xticks([1,30,60,90,120])
        axes[-1].set_xlabel('Sampled time slice (ordered index)')
        fig.supylabel('Normalized electricity (–)' if normalized else 'Electricity (PJ/time slice)',x=.025,fontsize=10)
        fig.legend(handles=_handles(active,colors),loc='lower center',bbox_to_anchor=(.53,.008),
                   ncol=4,frameon=False,fontsize=8.7,handlelength=1.1,columnspacing=1.0)
        fig.subplots_adjust(left=.11,right=.98,bottom=.27,top=.95,hspace=.31)
        _finish(fig,directory,name)

def mix_storage(shares,battery,scenarios,years,directory,name):
    styles={'BAU':('#414b57','o','-'),'ID':('#718b35','s','--'),'NZ':('#216477','^','-')}
    with plt.rc_context(STYLE):
        fig,axes=plt.subplots(1,2,figsize=(7.8,3.0))
        for scenario in scenarios:
            color,marker,linestyle=styles[scenario]
            re=shares.loc[scenario,True].reindex(years)
            b=battery.reindex([(scenario,y) for y in years],fill_value=0)
            for ax,values in zip(axes,[re.to_numpy(),b.to_numpy()]):
                ax.plot(years,values,color=color,marker=marker,ls=linestyle,lw=1.5,ms=3.5,label=scenario);_axes(ax)
            axes[0].annotate(f'{re.iloc[-1]:.1f}%',(2050,re.iloc[-1]),xytext=(3,0),textcoords='offset points',
                             fontsize=8.5,va='center',color=color)
            axes[1].annotate(f'{b.iloc[-1]:.2f}',xy=(2050,b.iloc[-1]),xytext=(2051,{'BAU':.08,'ID':1.15,'NZ':float(b.iloc[-1])}[scenario]),
                             fontsize=8.5,va='center',color=color,arrowprops=dict(arrowstyle='-',lw=.5,color=color))
        axes[0].set_ylim(0,108);axes[1].set_ylim(0,battery.max()*1.15)
        axes[0].set_ylabel('Renewable share (%)');axes[1].set_ylabel('Battery power (GW)')
        axes[0].set_title('a  Electricity mix',loc='left',fontsize=10,fontweight='bold')
        axes[1].set_title('b  Battery storage',loc='left',fontsize=10,fontweight='bold')
        for ax in axes:
            ax.set_xticks([years[0],2030,2040,years[-1]]);ax.set_xlim(years[0]-1,years[-1]+8);ax.set_xlabel('Model year')
        fig.legend(*axes[0].get_legend_handles_labels(),loc='lower center',bbox_to_anchor=(.53,.005),ncol=3,frameon=False,fontsize=9)
        fig.subplots_adjust(left=.09,right=.98,bottom=.26,top=.86,wspace=.35)
        _finish(fig,directory,name)

def regional(generation,uses,regions,scenarios,colors,directory,name):
    with plt.rc_context(STYLE):
        fig=plt.figure(figsize=(7.8,5.6))
        grid=fig.add_gridspec(3,3,height_ratios=[4,.65,.65],left=.13,right=.98,top=.91,bottom=.025,hspace=.18,wspace=.12)
        orders=[PRODUCTION[:-1],USES[:-1]]
        fig.suptitle('Regional electricity · 2050 (PJ/year)',y=.995,fontsize=10.5)
        limit=max(generation.sum(axis=1).max(),uses.sum(axis=1).max())*1.1
        for j,scenario in enumerate(scenarios):
            ax=fig.add_subplot(grid[0,j]);y=np.arange(len(regions))
            for sign,table,order in [(1,generation,orders[0]),(-1,uses,orders[1])]:
                frame=table.loc[scenario].reindex(index=regions,columns=order,fill_value=0);left=np.zeros(len(regions))
                for g in order:
                    values=sign*frame[g].to_numpy()
                    ax.barh(y,values,left=left,height=.7,color=colors[g],edgecolor='white',lw=.25);left+=values
            ax.set_yticks(y,regions if j==0 else ['']*len(regions));ax.invert_yaxis();ax.set_xlim(-limit,limit)
            ax.axvline(0,color='#65707c',lw=.8);ax.set_xticks([-100,0,100]);_axes(ax,horizontal=True)
            ax.set_title(scenario,fontweight='bold')
        for r,(table,order) in enumerate(zip([generation,uses],orders),1):
            legend=fig.add_subplot(grid[r,:]);legend.axis('off');active=[g for g in order if g in table and table[g].sum()>1e-8]
            legend.legend(handles=_handles(active,colors),loc='center',ncol=3,frameon=False,fontsize=8.8,handlelength=1.1)
        _finish(fig,directory,name)
