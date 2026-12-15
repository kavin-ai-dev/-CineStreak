"""Curated, bounded film guides. Story order is by main narrative, not flashbacks."""

def guide(slug, name, description, films, story, source, note, theme):
    ids = [row[0] for row in films]
    if len(ids) != len(set(ids)) or (story is not None and sorted(story) != sorted(ids)):
        raise ValueError('Invalid guide order: '+slug)
    return dict(slug=slug,name=name,description=description,films=tuple(films),story=tuple(story) if story is not None else None,source=source,note=note,theme=theme)

GUIDES = (
    guide('infinity-saga','Marvel · The Infinity Saga','The 23 feature films of MCU Phases One through Three.',[
        (1726,'Iron Man',2008),(1724,'The Incredible Hulk',2008),(10138,'Iron Man 2',2010),(10195,'Thor',2011),(1771,'Captain America: The First Avenger',2011),(24428,'The Avengers',2012),(68721,'Iron Man 3',2013),(76338,'Thor: The Dark World',2013),(100402,'Captain America: The Winter Soldier',2014),(118340,'Guardians of the Galaxy',2014),(99861,'Avengers: Age of Ultron',2015),(102899,'Ant-Man',2015),(271110,'Captain America: Civil War',2016),(284052,'Doctor Strange',2016),(283995,'Guardians of the Galaxy Vol. 2',2017),(315635,'Spider-Man: Homecoming',2017),(284053,'Thor: Ragnarok',2017),(284054,'Black Panther',2018),(299536,'Avengers: Infinity War',2018),(363088,'Ant-Man and the Wasp',2018),(299537,'Captain Marvel',2019),(299534,'Avengers: Endgame',2019),(429617,'Spider-Man: Far From Home',2019)],
        [1771,299537,1726,10138,1724,10195,24428,76338,68721,100402,118340,283995,99861,102899,271110,284054,315635,284052,284053,363088,299536,299534,429617],
        'https://www.hulu.com/guides/how-to-watch-marvel-movies-in-order','Story order follows the main narrative; some events overlap. Release order is recommended for first-time viewers. This is not a complete Doomsday preparation guide: later phases, shows and specials are excluded.','marvel'),
    guide('skywalker','Star Wars · Skywalker Saga','The nine numbered episodes, from the original trilogy to the sequels.',[
        (11,'Star Wars: A New Hope',1977),(1891,'The Empire Strikes Back',1980),(1892,'Return of the Jedi',1983),(1893,'The Phantom Menace',1999),(1894,'Attack of the Clones',2002),(1895,'Revenge of the Sith',2005),(140607,'The Force Awakens',2015),(181808,'The Last Jedi',2017),(181812,'The Rise of Skywalker',2019)],
        [1893,1894,1895,11,1891,1892,140607,181808,181812], 'https://www.starwars.com/news/star-wars-movies-and-series-guide','Numbered films only; spin-offs and television shows are outside this guide. Release order preserves the original reveals.','stars'),
    guide('wizarding','Wizarding World','Eight Harry Potter films and three Fantastic Beasts films.',[
        (671,"Harry Potter and the Philosopher's Stone",2001),(672,'Harry Potter and the Chamber of Secrets',2002),(673,'Harry Potter and the Prisoner of Azkaban',2004),(674,'Harry Potter and the Goblet of Fire',2005),(675,'Harry Potter and the Order of the Phoenix',2007),(767,'Harry Potter and the Half-Blood Prince',2009),(12444,'Harry Potter and the Deathly Hallows: Part 1',2010),(12445,'Harry Potter and the Deathly Hallows: Part 2',2011),(259316,'Fantastic Beasts and Where to Find Them',2016),(338952,'Fantastic Beasts: The Crimes of Grindelwald',2018),(338953,'Fantastic Beasts: The Secrets of Dumbledore',2022)],
        [259316,338952,338953,671,672,673,674,675,767,12444,12445],'https://www.harrypotter.com/discover/films','Fantastic Beasts takes place decades before the Harry Potter films. Release order is a good first introduction.','magic'),
    guide('lcu','Lokesh Cinematic Universe','Start with the first three interconnected Tamil feature films.',[(587030,'Kaithi',2019),(743563,'Vikram',2022),(949229,'Leo',2023)],None,'https://indianexpress.com/article/entertainment/tamil/lokesh-kanagaraj-reveals-his-plans-for-lcu-shares-final-update-on-thalapathy-vijays-leo-2-9656026/','Recommended release order. A separate story chronology is not provided because flashbacks and future instalments complicate it. This is a starter guide, not a complete franchise timeline.','lcu'),
)
BY_SLUG = {g['slug']: g for g in GUIDES}


def ordered_films(g, mode):
    if mode == 'story' and g['story'] is not None:
        lookup = {f[0]: f for f in g['films']}
        return [lookup[i] for i in g['story']]
    return list(g['films'])


def progress(films, completed):
    rows = [dict(tmdb_id=i,title=t,year=y,watched=i in completed) for i,t,y in films]
    count = sum(row['watched'] for row in rows)
    return dict(rows=rows,completed=count,total=len(rows),percent=round(100*count/len(rows)) if rows else 0,next_title=next((r for r in rows if not r['watched']),None))
