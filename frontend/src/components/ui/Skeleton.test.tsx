
import { describe, expect, it } from 'vitest'
import { render } from '@testing-library/react'
import { Skeleton } from './Skeleton'

describe('Skeleton component', () => {
    it('renders the default number of lines', () => {
        const { container } = render(<Skeleton />)

        expect(container.firstChild).toMatchSnapshot()
    })

    it('renders the requested number of lines', () => {
        const { container } = render(<Skeleton lines={5} />)

        expect(container.firstChild).toMatchSnapshot()
    })
})
