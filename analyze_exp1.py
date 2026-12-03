#!/usr/bin/env python3
"""Analyze explicit Exp1 run directories, never silently mix smoke and full runs."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import statistics
import textwrap

import os
import tempfile
import sys
sys.dont_write_bytecode = True
_mpl_config = tempfile.TemporaryDirectory(prefix="exp1-mpl-")
os.environ['MPLCONFIGDIR'] = _mpl_config.name
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from harness.results import write_json
from harness.stats import bootstrap_task_means, wilson
from harness.tasks import ROOT


def read_runs(paths: list[Path], include_smoke: bool = False) -> list[dict]:
    rows, seen = [], set()
    for path in paths:
        manifest = json.loads((path / 'manifest.json').read_text())
        if manifest['smoke'] and not include_smoke:
            raise ValueError(f'{path} is a smoke run; use --include-smoke explicitly')
        records = json.loads((path / 'results.json').read_text())
        config = manifest['config']
        expected = {(task_id,repeat) for task_id in config['task_ids'] for repeat in range(config['repeats'])}
        actual = {(r['id'],r['repeat']) for r in records}
        if not manifest['complete'] or len(records) != manifest['expected_rows'] or actual != expected or len(actual) != len(records):
            raise ValueError(f'{path} is incomplete or has duplicate/missing task-repeat records')
        for row in records:
            row = dict(row, suite_hash=config['suite_hash'])
            identity = (row['base_url'],row['model_name'],row['temperature'],row['id'],row['seed'])
            if identity in seen:
                raise ValueError(f'Duplicate inference observation: {identity}')
            seen.add(identity)
            rows.append(row)
    if not rows:
        raise ValueError('No observations')
    # Distinct runs with differing task sets or seeds should be compared separately.
    for key, group in group_by(rows, lambda r:(r['model'],r['temperature'])).items():
        if len({r['run_id'] for r in group}) != 1:
            raise ValueError(f'Multiple runs for {key}; analyze them separately')
    return rows


def group_by(rows, key):
    result = defaultdict(list)
    for row in rows:
        result[key(row)].append(row)
    return result


def summarize(rows: list[dict], draws: int) -> dict:
    task_scores = {key:[r['score'] for r in group] for key,group in group_by(rows,lambda r:r['id']).items()}
    repeats = group_by(rows,lambda r:r['repeat'])
    pass_count = sum(r['pass'] for r in rows)
    low,high = wilson(pass_count,len(rows))
    score_low,score_high = bootstrap_task_means(task_scores,draws)
    repeat_scores = [statistics.mean(r['score'] for r in group) for group in repeats.values()]
    flip_flags = [len({r['pass'] for r in group}) > 1 for group in group_by(rows,lambda r:r['id']).values()]
    latencies = [r['latency_s'] for r in rows]
    def token_mean(key):
        values = [r[key] for r in rows if r[key] is not None]
        return statistics.mean(values) if values else None
    return dict(n_tasks=len(task_scores),n_observations=len(rows),repeats=len(repeats),
        passes=pass_count,pass_rate=pass_count/len(rows),pass_ci_low=low,pass_ci_high=high,
        mean_score=statistics.mean(r['score'] for r in rows),score_ci_low=score_low,score_ci_high=score_high,
        repeat_score_min=min(repeat_scores),repeat_score_max=max(repeat_scores),
        repeat_score_spread=max(repeat_scores)-min(repeat_scores),
        task_flip_rate=statistics.mean(flip_flags) if len(repeats)>1 else None,
        latency_mean_s=statistics.mean(latencies),latency_median_s=statistics.median(latencies),
        prompt_tokens_mean=token_mean('prompt_tokens'),completion_tokens_mean=token_mean('completion_tokens'),
        token_usage_missing=sum(r['prompt_tokens'] is None or r['completion_tokens'] is None for r in rows))


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open('w',newline='') as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)


def plots(rows, summary, flips, destination):
    plt.rcParams.update({'font.size':12,'axes.spines.top':False,'axes.spines.right':False,
                         'axes.grid':True,'grid.alpha':0.2,'figure.facecolor':'white'})
    models = sorted({r['model'] for r in rows})
    for temperature in sorted({r['temperature'] for r in rows}):
        selected = [r for r in rows if r['temperature'] == temperature]
        current = [s for s in summary if s['temperature'] == temperature]
        categories = [c for c in ('math','code','digest') if any(r['category']==c for r in selected)]
        subtitle = f'T={temperature:g}; {len({r["id"] for r in selected})} tasks; {len(selected)} observations; original cached inference costs'
        fig, ax = plt.subplots(figsize=(12,7),layout='constrained')
        width = 0.8/len(models)
        for j,model in enumerate(models):
            data = [next((s for s in current if s['model']==model and s['category']==cat),None) for cat in categories]
            available = [(i,s) for i,s in enumerate(data) if s]
            x = [i-.4+width*(j+.5) for i,s in available]
            y = [s['pass_rate'] for i,s in available]
            error = [[s['pass_rate']-s['pass_ci_low'] for i,s in available],
                     [s['pass_ci_high']-s['pass_rate'] for i,s in available]]
            ax.bar(x,y,width,label=model,color=model_color(model),yerr=error,capsize=5)
        ax.set(xticks=range(len(categories)),xticklabels=categories,ylim=(0,1.08),ylabel='Pass rate',xlabel='Task category',
               title='Pass rate by category — 95% Wilson intervals\n'+subtitle)
        ax.legend(); fig.savefig(destination/f'pass-rates-t{temperature:g}.png',dpi=150); plt.close(fig)

        data = [f for f in flips if f['temperature']==temperature]
        fig, ax = plt.subplots(figsize=(12,7),layout='constrained')
        ids = sorted({r['id'] for r in selected})
        matrix = [[next((f['flip'] if f['flip'] is not None else float('nan') for f in data if f['model']==model and f['id']==tid),float('nan')) for tid in ids] for model in models]
        cmap = plt.get_cmap('YlOrRd').copy(); cmap.set_bad('#cccccc')
        image = ax.imshow(matrix,vmin=0,vmax=1,aspect='auto',cmap=cmap)
        ax.set(yticks=range(len(models)),yticklabels=models,xticks=range(len(ids)),xticklabels=ids,
               xlabel='Task (gray = fewer than two repeats)',ylabel='Model',title='Pass/fail changes across repeats (0 = stable, 1 = changed)\n'+subtitle)
        plt.setp(ax.get_xticklabels(),rotation=90,fontsize=12)
        ax.grid(False); fig.colorbar(image,ax=ax,ticks=[0,1]); fig.savefig(destination/f'flips-t{temperature:g}.png',dpi=150); plt.close(fig)

        fig, axes = plt.subplots(1,2,figsize=(12,7),layout='constrained')
        for ax,key,label in zip(axes,['latency_s','total_tokens'],['Inference wall-clock seconds','Total prompt + completion tokens']):
            values=[]; labels=[]
            for model in models:
                group=[r for r in selected if r['model']==model]
                vals=[r['latency_s'] for r in group] if key=='latency_s' else [r['prompt_tokens']+r['completion_tokens'] for r in group if r['prompt_tokens'] is not None and r['completion_tokens'] is not None]
                if vals:
                    values.append(vals); labels.append(model)
            if values:
                boxes = ax.boxplot(values,tick_labels=labels,showmeans=True,patch_artist=True)
                for box, model in zip(boxes['boxes'], labels):
                    box.set_facecolor(model_color(model)); box.set_alpha(.65)
            ax.set(xlabel='Model',ylabel=label,title=label+' per task observation')
        fig.suptitle('Latency and token distributions\n'+subtitle)
        fig.savefig(destination/f'costs-t{temperature:g}.png',dpi=150); plt.close(fig)

        headline_table(current, destination/f'headline-t{temperature:g}.png')


COLORS = {'cheap': '#D97706', 'strong': '#2563AB'}


def model_color(model):
    return next((color for name, color in COLORS.items() if name in model.lower()), '#64748B')


def table_png(headers, cells, title, subtitle, path, models):
    # Start on a standard canvas, then crop to the actual table and title.
    fig, ax = plt.subplots(figsize=(12, 7))
    ax.axis('off')
    height = .085 * (len(cells) + 1)
    table = ax.table(cellText=cells, colLabels=headers, cellLoc='center',
                     bbox=[0, .85-height, 1, height])
    table.auto_set_font_size(False)
    table.set_fontsize(12)
    for (r, c), cell in table.get_celld().items():
        cell.set_edgecolor('white')
        cell.set_facecolor('#E2E8F0' if r == 0 else '#F1F5F9')
        if r == 0:
            cell.set_text_props(weight='bold')
        elif c == 0:
            cell.set_text_props(color=model_color(models[r-1]), weight='bold')
    table.auto_set_column_width(list(range(len(headers))))
    title_artist = ax.text(.5, .99, title, ha='center', fontsize=18, weight='bold')
    subtitle_artist = ax.text(.5, .91, subtitle, ha='center', fontsize=12)
    fig.canvas.draw()
    from matplotlib.transforms import Bbox
    box = Bbox.union([artist.get_window_extent(fig.canvas.get_renderer())
                      for artist in (table, title_artist, subtitle_artist)])
    fig.savefig(path, dpi=150, bbox_inches=box.transformed(fig.dpi_scale_trans.inverted()).expanded(1.02, 1.08))
    plt.close(fig)


def headline_table(summary, path):
    data = [s for s in summary if s['category'] == 'all']
    cells = []
    for s in data:
        cells.append([s['model'], f'{s["temperature"]:g}', f'{s["n_tasks"]} × {s["repeats"]}',
                      f'{s["pass_rate"]:.1%} [{s["pass_ci_low"]:.1%}, {s["pass_ci_high"]:.1%}]',
                      f'{s["mean_score"]:.3f} [{s["score_ci_low"]:.3f}, {s["score_ci_high"]:.3f}]',
                      f'{s["latency_mean_s"]:.2f}',
                      f'{s["completion_tokens_mean"]:.1f}' if s['completion_tokens_mean'] is not None else 'missing'])
    table_png(['Model', 'T', 'n tasks ×\nrepeats', 'Pass rate [95% CI]', 'Mean score [95% CI]',
               'Sec/task', 'Completion\ntokens/task'], cells, 'Exp1 headline results',
              'n shown per run; pass CI: descriptive Wilson; score CI: task bootstrap; costs per observation',
              path, [s['model'] for s in data])


def noise_summary(rows, draws):
    result = []
    for model in sorted({r['model'] for r in rows}):
        sampled = [r for r in rows if r['model'] == model and r['temperature'] == .7]
        repeats = group_by(sampled, lambda r: r['repeat'])
        tasks = group_by(sampled, lambda r: r['id'])
        rates = [statistics.mean(r['pass'] for r in group) for _, group in sorted(repeats.items())]
        low, high = bootstrap_task_means({tid: [r['pass'] for r in group] for tid, group in tasks.items()}, draws) if tasks else (None, None)
        spread = 100*(max(rates)-min(rates)) if len(rates)>1 else None
        half = 100*(high-low)/2 if tasks else None
        result.append(dict(model=model, temperature=.7, n_tasks=len(tasks), repeats=len(rates),
                           repeat_pass_rates=json.dumps(rates), spread_pp=spread,
                           task_flip_rate=statistics.mean(len({r['pass'] for r in group})>1 for group in tasks.values()) if len(rates)>1 else None,
                           bootstrap_ci_low=low, bootstrap_ci_high=high, bootstrap_half_width_pp=half,
                           smallest_change_i_would_trust_pp=max(spread, 2*half) if spread is not None else None))
    return result


def blog_plots(rows, summary, repeats, noise, destination):
    from matplotlib.lines import Line2D
    from matplotlib.ticker import PercentFormatter
    models = sorted({r['model'] for r in rows})
    categories = ['all'] + sorted({r['category'] for r in rows})
    labels = [(model, cat) for cat in categories for model in models]
    sample_text = '; '.join(f'{s["model"]} T={s["temperature"]:g}: n={s["n_tasks"]} × {s["repeats"]} repeats'
                            for s in summary if s['category']=='all')
    def canvas(title, subtitle=sample_text):
        fig, ax = plt.subplots(figsize=(12,7), layout='constrained')
        fig.suptitle(title, fontsize=18, weight='bold')
        ax.set_title(textwrap.fill(subtitle, 110), fontsize=12, pad=14)
        return fig, ax
    def save(fig, name):
        fig.savefig(destination/name, dpi=150)
        plt.close(fig)
    fig, ax = canvas('How large is repeat-to-repeat pass-rate noise?')
    for y, (model, cat) in enumerate(labels):
        sampled = [s for s in repeats if s['model']==model and s['category']==cat and s['temperature']==.7]
        greedy = next((s for s in summary if s['model']==model and s['category']==cat and s['temperature']==0), None)
        color = model_color(model)
        if sampled:
            rates = [s['pass_rate'] for s in sampled]
            ax.plot([min(rates), max(rates)], [y,y], color=color, lw=5, alpha=.45)
            offsets = [(i-(len(rates)-1)/2)*.13 for i in range(len(rates))]
            ax.scatter(rates, [y+offset for offset in offsets], color=color, s=55, zorder=3)
            ax.text(1.02, y, f'{100*(max(rates)-min(rates)):.1f} pp', va='center', fontsize=12)
        else:
            ax.text(1.02, y, 'unavailable', va='center', fontsize=12)
        if greedy:
            ax.scatter(greedy['pass_rate'], y, marker='D', facecolor='white', edgecolor=color, linewidth=2, s=80, zorder=4)
    ax.set(yticks=range(len(labels)), yticklabels=[f'{m} · {c}' for m,c in labels], xlim=(-.03,1.2), xlabel='Strict pass rate (annotation: sampled spread in percentage points)')
    ax.set_xticks([0,.2,.4,.6,.8,1])
    ax.xaxis.set_major_formatter(PercentFormatter(1)); ax.invert_yaxis()
    ax.legend(handles=[Line2D([],[],marker='o',color='gray',label='T=0.7 repeats / min–max band'), Line2D([],[],marker='D',markerfacecolor='white',color='gray',linestyle='',label='T=0 greedy')], loc='upper center', bbox_to_anchor=(.5, -.13), ncol=2)
    save(fig, 'repeats.png')

    fig, ax = canvas('Strict pass versus partial credit · greedy T=0', '; '.join(f'{s["model"]}: n={s["n_tasks"]} tasks' for s in summary if s['category']=='all' and s['temperature']==0))
    for y, (model, cat) in enumerate(labels):
        s = next((s for s in summary if s['model']==model and s['category']==cat and s['temperature']==0), None)
        if s:
            ax.plot([s['pass_rate'],s['mean_score']], [y,y], color=model_color(model), lw=3)
            ax.scatter(s['pass_rate'],y,marker='D',color=model_color(model),s=75)
            ax.scatter(s['mean_score'],y,marker='o',facecolor='white',edgecolor=model_color(model),linewidth=2,s=75)
            ax.text(1.02,y,f'n={s["n_tasks"]}',va='center')
    ax.set(yticks=range(len(labels)),yticklabels=[f'{m} · {c}' for m,c in labels],xlim=(-.03,1.15),xlabel='Pass rate / mean partial-credit score (0–1)')
    ax.invert_yaxis()
    ax.legend(handles=[Line2D([],[],marker='D',color='gray',linestyle='',label='Strict pass rate'),Line2D([],[],marker='o',markerfacecolor='white',color='gray',linestyle='',label='Mean score')],loc='upper center', bbox_to_anchor=(.5, -.13), ncol=2)
    save(fig,'pass-vs-score.png')

    fig, ax = canvas('Tasks that change pass/fail across sampled repeats', 'T=0.7; n = distinct tasks in each category; labels show observed repeat count')
    width=.8/len(models)
    for j,model in enumerate(models):
        for i,cat in enumerate(categories):
            s=next((s for s in summary if s['model']==model and s['category']==cat and s['temperature']==.7),None)
            x=i-.4+width*(j+.5)
            if s and s['task_flip_rate'] is not None:
                ax.bar(x,s['task_flip_rate'],width,color=model_color(model))
                ax.text(x,s['task_flip_rate']+.025,f'n={s["n_tasks"]}\nk={s["repeats"]}',ha='center',fontsize=12)
            else:
                ax.text(x,.03,'N/A',ha='center',fontsize=12)
    ax.set(xticks=range(len(categories)),xticklabels=categories,ylim=(0,1.18),ylabel='Share of tasks with any pass/fail change')
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.legend(handles=[Line2D([],[],color=model_color(m),lw=8,label=m) for m in models])
    save(fig,'flips.png')
    cells=[]
    for s in noise:
        fmt=lambda value: f'{value:.1f} pp' if value is not None else 'N/A'
        cells.append([s['model'],f'{s["n_tasks"]} × {s["repeats"]}',
                      ' / '.join(f'{v:.1%}' for v in json.loads(s['repeat_pass_rates'])) or 'unavailable',
                      fmt(s['spread_pp']),f'{s["task_flip_rate"]:.1%}' if s['task_flip_rate'] is not None else 'N/A',
                      fmt(s['bootstrap_half_width_pp']),fmt(s['smallest_change_i_would_trust_pp'])])
    table_png(['Model','n tasks ×\nrepeats','Repeat pass rates\n(repeat ID order)','Spread','Task flip\nrate','95% bootstrap\nhalf-width','Smallest change\nI would trust'],cells,
              'Pass-rate noise floor · sampled T=0.7','Task-cluster bootstrap; trust threshold = max(spread, 2 × half-width); units: percentage points',destination/'noise-floor.png',models)
    headline_table(summary,destination/'headline.png')


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs',nargs='+',type=Path,help='Explicit directories containing manifest.json and results.json')
    parser.add_argument('--include-smoke',action='store_true')
    parser.add_argument('--output-dir',type=Path,default=ROOT/'results'/'analysis')
    parser.add_argument('--charts-dir',type=Path,default=ROOT/'charts')
    parser.add_argument('--bootstrap-draws',type=int,default=2000)
    args=parser.parse_args()
    if args.bootstrap_draws < 1:
        parser.error('--bootstrap-draws must be positive')
    try:
        rows=read_runs(args.runs,args.include_smoke)
    except ValueError as exc:
        parser.error(str(exc))
    args.output_dir.mkdir(parents=True,exist_ok=True); args.charts_dir.mkdir(parents=True,exist_ok=True)
    summary=[]; repeat_rows=[]; flips=[]; task_costs=[]
    for (model,temp),group in group_by(rows,lambda r:(r['model'],r['temperature'])).items():
        for category, subset in [('all',group), *sorted(group_by(group,lambda r:r['category']).items())]:
            summary.append(dict(model=model,temperature=temp,category=category,**summarize(subset,args.bootstrap_draws)))
            for repeat,observations in sorted(group_by(subset,lambda r:r['repeat']).items()):
                repeat_rows.append(dict(model=model,temperature=temp,category=category,repeat=repeat,**summarize(observations,args.bootstrap_draws)))
        for tid,observations in group_by(group,lambda r:r['id']).items():
            flags=[r['pass'] for r in observations]
            flips.append(dict(model=model,temperature=temp,id=tid,repeats=len(flags),
                              pass_rate=statistics.mean(flags),flip=int(len(set(flags))>1) if len(flags)>1 else None))
            task_costs.append(dict(model=model,temperature=temp,id=tid,**summarize(observations,args.bootstrap_draws)))
    noise = noise_summary(rows, args.bootstrap_draws)
    write_csv(args.output_dir/'noise-floor.csv', noise)
    notes = ['Wilson intervals on pooled repeat observations are descriptive: repeats of a task are correlated. Per-repeat Wilson intervals are in repeat_summary.csv.',
             'Mean-score 95% percentile bootstrap resamples tasks as clusters, retaining their repeats; 2000 draws by default, fixed seed 731.',
             'repeats.png noise band is min/max strict pass rate across T=0.7 repeats; dots are individual repeats (vertically offset to reveal overlap). Existing repeat_score_* fields still describe score variation. Flip rate is the fraction of tasks with any pass/fail change; K=1 is unavailable.',
             'Cache hits retain original measured inference latency and token usage, not cache lookup costs.',
             'This handcrafted suite is not a representative random population sample; CIs do not establish external validity.']
    for filename,records in [('summary',summary),('repeat_summary',repeat_rows),('task_flips',flips),('task_costs',task_costs)]:
        write_csv(args.output_dir/(filename+'.csv'),records)
        write_json(args.output_dir/(filename+'.json'),records)
    write_json(args.output_dir/'methodology.json',dict(notes=notes,bootstrap_draws=args.bootstrap_draws,
               bootstrap_seed=731,noise_floor=dict(
                   temperature=0.7, repeat_order='Ascending repeat ID',
                   bootstrap='Resample n tasks with replacement, retaining all repeats per task; average task pass fractions. Percentile 95% interval.',
                   half_width_pp='100 * (bootstrap 97.5th percentile - 2.5th percentile) / 2',
                   spread_pp='100 * (maximum repeat pass rate - minimum repeat pass rate)',
                   smallest_change_i_would_trust='max(spread_pp, 2 * bootstrap_half_width_pp); descriptive heuristic, not a significance test or a CI for a paired model difference',
                   missing='Models without T=0.7 observations are unavailable; all observed repeats are used (three in the intended design).'),runs=[str(p.resolve()) for p in args.runs],smoke=args.include_smoke))
    plots(rows,summary,flips,args.charts_dir)
    blog_plots(rows,summary,repeat_rows,noise,args.charts_dir)
    for s in noise:
        print(f"{s['model']}: sampled tasks={s['n_tasks']}, repeats={s['repeats']}, repeat pass rates={s['repeat_pass_rates']}, spread={s['spread_pp']} pp, flip rate={s['task_flip_rate']}, bootstrap half-width={s['bootstrap_half_width_pp']} pp, trust threshold={s['smallest_change_i_would_trust_pp']} pp")
    print(f'Analyzed {len(rows)} observations from {len(args.runs)} runs. Tables: {args.output_dir}; PNGs: {args.charts_dir}')


if __name__ == '__main__':
    main()
