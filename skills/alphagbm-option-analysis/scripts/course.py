"""Local learning path from the website's actual, access-labelled curriculum."""
import json
from pathlib import Path
import workflow


def run(args, item):
    source = json.loads((Path(__file__).parent / 'courses.json').read_text())
    course = next(x for x in source['courses'] if x['slug'] == item['course'])
    language = 'Zh' if args.lang == 'zh' else 'En'
    rows = course['chapters']
    if args.chapter:
        rows = [x for x in rows if x['slug'] == args.chapter]
        if not rows:
            raise workflow.WorkflowError('CHAPTER_NOT_FOUND', 'Use a chapter slug from the course outline.')
    elif args.query:
        term = args.query.casefold()
        rows = [x for x in rows if term in (x['title'+language]+' '+json.dumps(x['sections'],ensure_ascii=False)).casefold()]
    prefix = 'https://www.alphagbm.com/'+args.lang+'/knowledge/courses/'+course['slug']
    chapters = []
    for row in rows:
        chapter = {'slug':row['slug'], 'title':row['title'+language],
                   'access':{'guest':'public','free':'sign_in','plus':'membership'}[row['accessLevel']],
                   'minutes':row['readTimeMin'],'updatedAt':row['updatedAt'],
                   'topics':[s['title'+language] for s in row['sections']], 'url':prefix+'/'+row['slug']}
        if args.chapter and args.lang=='zh' and 'publicChineseText' in row:
            chapter['publicChapterText']=row['publicChineseText']
        chapters.append(chapter)
    return {'status':'learning_guide','course':course['title'+language], 'url':prefix,
            'chapters':chapters,'curriculumSourceCommit':source['sourceCommit'],
            'contentLanguage':'zh','fullEnglishTranslation':False,
            'nextStep':('选一章：阅读 → 用自己的话解释 → 完成一个情景练习。' if args.lang=='zh'
                        else 'Choose a chapter: read, explain it in your own words, then work through one scenario.'),
            'usage':{'units':0,'scope':'local_curriculum_and_public_reading_only'}}
