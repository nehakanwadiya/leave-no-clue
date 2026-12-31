import { load, save } from '../../src/settings';

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;

async function draw() {
  const { on, keep } = await load();
  $<HTMLInputElement>('on').checked = on;
  $('state').textContent = on ? 'On. Your details become labels when you press Send.' : 'Off. Messages are sent as you typed them.';
  $('kept').hidden = !keep.length;
  $('words').replaceChildren(...keep.map((word) => {
    const row = document.createElement('li');
    const name = document.createElement('span');
    const remove = document.createElement('button');
    name.textContent = word;
    remove.textContent = 'Hide again';
    remove.onclick = async () => {
      await save({ keep: keep.filter((w) => w !== word) });
      await draw();
    };
    row.append(name, remove);
    return row;
  }));
}

$('on').addEventListener('change', async (e) => {
  await save({ on: (e.target as HTMLInputElement).checked });
  await draw();
});
void draw();
